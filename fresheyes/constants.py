"""Fixed values: the ones spec.md fixes and never lets a setting change.

Everything a person may change lives in defaults/settings.json (spec.md,
Settings, whose table lists exactly its keys). What is here is either part of
the contract (file names, exit codes, the oldest claude that works) or one of
the things spec.md says are never settable (the read-only tools, safe mode,
the effort cap, where fresheyes writes).
"""

# The variable set in every process fresheyes starts; every fresheyes hook
# exits at once when it sees it (spec.md, The processes code starts).
INNER_ENV = 'FRESHEYES_INNER'
INNER_VALUE = '1'

# The oldest claude whose flags fresheyes uses (spec.md, Errors).
MIN_CLAUDE_VERSION = (2, 1, 332)

# Never settable (spec.md, Settings): the read tools, safe mode, the cap.
READ_TOOLS = 'Read,Grep,Glob'
FIXER_TOOLS = 'Read,Grep,Glob,Edit'
EFFORT_ORDER = ('low', 'medium', 'high', 'xhigh', 'max')
EFFORT_CAP = 'high'

# Where fresheyes writes (spec.md, Files).
STATE_DIR = '.fresheyes'
USER_DIR = ('.claude', 'fresheyes')
PROJECT_LAYER_DIR = ('.claude', 'fresheyes')
RUNS_DIR = 'fresheyes-runs'
SYSTEM_TMP = '/tmp'
# The most entries a deny list may name; Claude Code refuses a settings
# file over 2 MiB, so a longer list fails the process with a clear reason.
MAX_DENY_RULES = 5000
FRONT_DOOR_NAME = 'front-door.json'
PLUGINS_NAME = 'plugins.json'
ISOLATION_NAME = 'isolation.json'
NOTICES_NAME = 'notices.jsonl'
USERCONFIG_NAME = 'userconfig.json'
SETTINGS_NAME = 'settings.json'

# The variable prefix Claude Code gives a hook for each userConfig value.
OPTION_PREFIX = 'CLAUDE_PLUGIN_OPTION_'
PROJECT_DIR_ENV = 'CLAUDE_PROJECT_DIR'
# The session id Claude Code gives the commands a session runs (after_ask).
SESSION_ENV = 'CLAUDE_CODE_SESSION_ID'

# Exit codes of the front door (spec.md, The front door).
EXIT_DONE = 0
EXIT_AUTHOR = 1
EXIT_ERROR = 2
EXIT_PERSON = 3

# The steps that start a model process (spec.md, Settings: steps.<step>).
STEPS = ('discovery', 'fixer', 'fix_checker', 'break_checker', 'cause_finder',
         'synthesizer', 'cause_checker')

# The automatic review hook's own time limit, in seconds (spec.md, Automatic
# review): hooks/hooks.json gives the hook this timeout.
HOOK_LIMIT_S = 1000
