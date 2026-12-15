# /bin/bash
#######################################################
# V2 stage 1 -- driver generation
#   docs/sample-extract-design-v2.md  §2.2, §3.1
#
# v1's inner select (qqq_ffm8.sh L36-44) standalone. Selects e.id only.
# Evaluated ONCE; the ids file freezes the sample so rand() cannot re-roll.
#
# stdout = a '#START=... FINISH=...' line, then entry ids, one per line
#          -> redirect to the ids file
# stderr = settings + the query + timing
#
#   bash samples_driver.sh > entries.ids
#   bash samples_driver.sh 2026-09-06 2026-09-11 1000 > entries.ids
#
# rand() is remarked; LIMIT is the active cap. To sample: uncomment RATIO and
# the rand() line in the query, and set LIMIT high or remove it.
#######################################################
START="'${1:-2026-09-06}'";FINISH="'${2:-2026-09-11}'";
LIMIT="${3:-1000}"
RATIO=0.25
# Kaltura internal test/QA partner accounts. Their content is synthetic and not
# representative of customer media, so it is excluded from the ff6->8 verification set.
EXCL_PARTNERS="203422,2464251,1578831"
########################################################
Q="
select e.id
from kaltura.entry e
where (e.updated_at>$START and e.updated_at<$FINISH)
  and e.type=1 and e.media_type in (1,5) and e.status=2
  and e.partner_id not in ($EXCL_PARTNERS)
  and rand()<$RATIO
#  order by rand()  
  limit $LIMIT
"
{
  echo "== samples_driver.sh -- V2 driver generation"
  TZ=America/New_York date
  echo "START=$START  FINISH=$FINISH  LIMIT=$LIMIT  RATIO=${RATIO:-<remarked>}"
  echo "EXCL_PARTNERS=$EXCL_PARTNERS"
  echo "DB_SRV=${DB_SRV}  DB_USR=${DB_USR}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
echo "#START=${START//\'/} FINISH=${FINISH//\'/}"
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "$Q"
