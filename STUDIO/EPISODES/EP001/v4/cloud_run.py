# Cloud reproduction of EP001 (test copy only, never delivered): the owner's duration exception file lives only on the desktop and Claude
# never writes approvals/, so the 93.5 s length is allowed IN MEMORY for this process. usage: cloud_run.py EPDIR UNTIL
import sys, os
sys.path.insert(0, '/home/claude/work/s6/engine')
import stage6_episode_runner as R
R.DURATION_WINDOW = (35.0, 95.0)
os.chdir('/home/claude/work/s6'); sys.exit(R.run(sys.argv[1], sys.argv[2]))
