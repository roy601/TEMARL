"""Bounded multi-service collector: request parser, service modules, finite profile catalogue and handler.

Two separate decisions (SERVICE_PROFILES.md):

1. Deployment decision (the policy, BEFORE the next command): an agent executes a profile action. The profile
   is a high deployment: it takes one of the K=2 high-host slots, costs the high-host price (same as
   high_persona) every tick, and serves only after `prep` earlier ticks of the same profile.
2. Request handling (the world, WHEN a command arrives): the deployed profile classifies the arriving request from
   its own request fields (the raw command text recorded in CAM-LDS) and answers it with the module that
   supports that request class. An unsupported or unknown request is answered by the profile's primary module
   (the same degraded behaviour as a single-service decoy). The answer is then scored by the unchanged payoff
   table; the simulator uses the ground-truth technique labels only to score compatibility, never to choose.

The handler never reads technique labels, payoffs, targets, goals or random draws, and never takes a max over
responses. The request taxonomy below was written from program semantics after listing the program names of the
recorded commands and BEFORE any payoff statistic per request class was computed.
"""
import functools
import hashlib
import json
import re

MODULES = ('network', 'system', 'credential', 'file', 'desktop')
MODULE_RESPONSE = {'network': 1, 'system': 2, 'credential': 3, 'file': 4, 'desktop': 5}
CLASSES = MODULES + ('unknown',)

# Program (first meaningful token of the sanitized command) -> request class.
PROGRAMS = {
    'network': ('nmap', 'nikto', 'ffuf', 'dnsenum', 'curl', 'wget', 'get', 'tcpdump', 'netstat', 'ifconfig',
                'bettercap', 'ssh', 'scp', 'start', 'exploit', 'rustdesk', 'nc', 'ping'),
    'system': ('id', 'getuid', 'whoami', 'export', 'stty', 'lspci', 'lsusb', 'date', 'sysinfo', 'hostname', 'uname',
               'ps', 'dmesg', 'systemctl', 'python3', 'python', 'bash', 'sh', 'linpeas', 'chmod', 'chown', 'shell',
               'execute', 'crontab', 'docker', 'dpkg', 'apt', 'execstartpre', 'mkdir', 'ln', 'sed', 'userdel',
               'useradd', 'rm', 'echo', 'node', 'class', 'generate', 'process', 'tmp', 'kill'),
    'credential': ('sshpass', 'hydra', 'hashdump', 'secretsdump', 'mimikatz'),
    'file': ('cat', 'find', 'ls', 'cp', 'mv', 'tar', 'split', 'upload', 'download', 'put', 'head', 'tail', 'less',
             'more', 'grep', 'touch', 'wq', 'vi', 'vim', 'nano'),
    'desktop': ('click', 'key', 'close', 'move', 'items', 'wmctrl', 'xclip', 'xdg', 'firefox', 'history', 'terminal'),
}
PROGRAM_CLASS = {p: c for c, ps in PROGRAMS.items() for p in ps}
# Wrappers: the handler looks through them for the wrapped program (up to four tokens), else uses their own class.
WRAPPERS = {'sudo': 'system', 'cd': 'system', 'command': 'system'}
# Any of these tokens in the request marks credential material; it takes precedence over the program class.
CREDENTIAL_TOKENS = frozenset(('shadow', 'passwd', 'rsa', 'pem', 'password', 'passwords', 'pass', 'combo',
                               'hashdump', 'secretsdump', 'mimikatz', 'credentials', 'keytab'))
CREDENTIAL_PAIRS = (('process', 'dump'),)


def tokens(cmd):
    return [t.lower() for t in str(cmd).split('_') if t]


def request_class(cmd):
    """Deterministic request class from the request text only."""
    tok = tokens(cmd)
    if not tok:
        return 'unknown'
    if CREDENTIAL_TOKENS & set(tok) or any(a in tok and b in tok for a, b in CREDENTIAL_PAIRS):
        return 'credential'
    program = tok[0]
    if program in WRAPPERS:
        inner = next((t for t in tok[1:5] if t in PROGRAM_CLASS), None)
        return PROGRAM_CLASS[inner] if inner else WRAPPERS[program]
    if program in PROGRAM_CLASS:
        return PROGRAM_CLASS[program]
    if program.isdigit():
        return 'network'                                  # a bare address literal typed as a request
    raw = str(cmd).strip('_')
    if len(tok) == 1 and len(raw) >= 12 and re.fullmatch(r'[A-Za-z0-9]+', raw) and re.search(r'\d', raw) \
            and re.search(r'[A-Za-z]', raw):
        return 'desktop'                                  # free text typed into an interactive session
    return 'unknown'


# Finite catalogues. Each profile = (primary module, supported secondary modules...). Primary answers the rest.
CATALOGUES = {
    'primary': {'user': ('desktop', 'file', 'credential'),
                'server': ('system', 'file', 'network'),
                'admin': ('system', 'credential', 'network')},
    # predeclared coverage sensitivities (never the primary configuration)
    'narrow': {'user': ('desktop', 'file'),
               'server': ('system', 'file'),
               'admin': ('system', 'credential')},
    'wide': {'user': ('desktop', 'file', 'credential', 'network'),
             'server': ('system', 'file', 'network', 'credential'),
             'admin': ('system', 'credential', 'network', 'file')},
}
PROFILES = ('user', 'server', 'admin')            # action index = BASE_ACTIONS + position
BASE_ACTIONS = 6


def catalogue(name):
    if name not in CATALOGUES:
        raise ValueError('unknown catalogue ' + repr(name))
    cat = CATALOGUES[name]
    if tuple(cat) != PROFILES or any(len(set(m)) != len(m) or any(x not in MODULES for x in m) for m in cat.values()):
        raise RuntimeError('invalid catalogue ' + name)
    return cat


def supports(cat_name, profile, klass):
    return klass in catalogue(cat_name)[profile]


def handle(cat_name, profile, klass):
    """Response class with which a READY deployed profile answers a request of class `klass`."""
    modules = catalogue(cat_name)[profile]
    module = klass if klass in modules else modules[0]
    return MODULE_RESPONSE[module]


def profile_of(action):
    return PROFILES[int(action) - BASE_ACTIONS] if int(action) >= BASE_ACTIONS else None


@functools.lru_cache(None)
def request_table():
    """run_id -> tuple of request classes, one per recorded command (aligned with EpisodeSpec.commands)."""
    import common                                   # camlds_diagnostic (read-only)
    steps, _ = common.inventory()
    by_row = {x['source_row']: x for x in steps}
    table = {}
    for s in common.CFG['scenarios']:
        for split in ('train', 'val', 'test'):
            for r in common.runs(s, split):
                classes = tuple(request_class(by_row[row]['cmd']) for row in r['source_rows'])
                if len(classes) != len(r['commands']) or any(by_row[row]['run'] != r['id'] for row in r['source_rows']):
                    raise RuntimeError('request table misaligned for ' + r['id'])
                if table.setdefault(r['id'], classes) != classes:
                    raise RuntimeError('inconsistent request rows for ' + r['id'])
    return table


def identity():
    """Digest of the taxonomy, catalogues and handler semantics (goes into the frozen audit specification)."""
    blob = dict(modules=MODULES, response=MODULE_RESPONSE, programs=PROGRAMS, wrappers=WRAPPERS,
                credential_tokens=sorted(CREDENTIAL_TOKENS), pairs=CREDENTIAL_PAIRS, catalogues=CATALOGUES,
                profiles=PROFILES, unsupported='primary module answers', typed_text='>=12 alnum with letters and digits')
    return hashlib.sha256(json.dumps(blob, sort_keys=True).encode()).hexdigest()
