# Light approval

Status: off
Turned on by: <name>, <yyyy-mm-dd>
Limit: 3 in 7 days

With `Status: on`, the pipeline may merge a change that
`python .lintel/tools/approval.py` accepts, and a person reads it afterwards.
Everything else still waits for a person. Only a person changes this file, on
the main branch. To stop, set `Status: off`, or use the pipeline's own switch.

Turn it on once `python .lintel/tools/approval.py --evidence` says that there
is enough: 50 reviewed plans with no blocking defect found later in a change
rated low. One such defect stops it until 50 more are reviewed.

Because: <why this project gains from it, and who reads the merged changes, how often>
