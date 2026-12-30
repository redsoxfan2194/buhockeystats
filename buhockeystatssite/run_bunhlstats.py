'''Run bunhlstats.py with its email password loaded from a private file.

The password file lives in the home folder, outside the repo:
    ~/.buhockey_env
and holds one line:
    BUHOCKEY_EMAIL_PASSWORD=your app password
'''
import os
import runpy
import sys

VAR = 'BUHOCKEY_EMAIL_PASSWORD'
ENV_FILE = os.path.expanduser('~/.buhockey_env')
SITE_DIR = os.path.dirname(os.path.abspath(__file__))

# a variable that is already set wins over the file
if not os.environ.get(VAR) and os.path.isfile(ENV_FILE):
    with open(ENV_FILE, encoding='utf-8-sig') as f:
        for line in f:
            key, sep, value = line.partition('=')
            if sep and key.strip() == VAR:
                os.environ[VAR] = value.strip().strip('\'"')

if not os.environ.get(VAR):
    sys.exit(f'{VAR} is not set. Add it to {ENV_FILE}')

# bunhlstats.py reads ./nhl_players.csv, so run from the site folder
os.chdir(SITE_DIR)
runpy.run_path(os.path.join(SITE_DIR, 'bunhlstats.py'), run_name='__main__')
