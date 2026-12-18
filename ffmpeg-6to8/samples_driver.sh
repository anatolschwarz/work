# /bin/bash
#######################################################
# V2 stage 1 -- driver generation
#   docs/sample-extract-design-v2.md  §2.2, §3.1
#
# Selects the window's candidate entry ids (e.id only).
# Evaluated ONCE; the ids file freezes the sample so rand() cannot re-roll.
#
# stdout = a '#START=... FINISH=...' line, then entry ids, one per line
#          -> redirect to the ids file
# stderr = settings + the query + timing
#
#   bash samples_driver.sh > entries.ids
#   bash samples_driver.sh 2026-09-06 2026-09-11 1000 > entries.ids
#   bash samples_driver.sh 2026-09-06 2026-09-11 1000 full > entries.ids
#
# MODE ($4): ratio (default) = 'rand()<RATIO' + 'limit LIMIT' -- stops at LIMIT, so
#            the ids concentrate early in the scan order when LIMIT is reached;
#            full = 'order by rand()' + 'limit LIMIT' -- random over the full window.
#######################################################
START="'${1:-2026-09-06}'";FINISH="'${2:-2026-09-11}'";
LIMIT="${3:-1000}"
MODE="${4:-ratio}"
RATIO=0.25
case "$MODE" in
  ratio) RAND_COND="and rand()<$RATIO"; ORDER_BY="" ;;
  full)  RAND_COND="";                  ORDER_BY="order by rand()" ;;
  *) echo "samples_driver.sh: MODE must be ratio|full, got '$MODE'" >&2; exit 2 ;;
esac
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
  and exists(select 1 from kaltura.flavor_asset src
             where src.entry_id=e.id and src.status=2 and src.type=1
               and src.is_original=1
               and src.updated_at>$START and src.updated_at<$FINISH)
  $RAND_COND
  $ORDER_BY
  limit $LIMIT
"
# DB route (as query_jobs.dev.sh): local (WSL via SDM, after 'source kaltura.env;
# export KALTURA_DB_PORT') when KALTURA_DB_PORT is set; else the read-only defaults file
if [[ -n "$KALTURA_DB_PORT" ]]; then
  MYSQL_CONN=(-h127.0.0.1 -P"$KALTURA_DB_PORT"); DB_ROUTE="SDM 127.0.0.1:${KALTURA_DB_PORT}"
else
  if [[ -z "${DB_SRV}" ]]; then DB_SRV="nvp1-db-operation1b.nvp1.ovp.kaltura.prod"; fi
  if [[ -z "${KALTURA_REGION}" ]]; then KALTURA_REGION=$(hostname | awk -F'-' '{print $1}'); fi
  if [[ -z "${SCRIPTS_FOLDER}" ]]; then SCRIPTS_FOLDER=/web/content/shared/bin/scripts; fi
  MYSQL_CNF="${SCRIPTS_FOLDER}/kaltura_read_${KALTURA_REGION}.cnf"
  MYSQL_CONN=(--defaults-extra-file="${MYSQL_CNF}" -h"${DB_SRV}"); DB_ROUTE="DB_SRV=${DB_SRV}  CNF=${MYSQL_CNF}"
fi
{
  echo "== samples_driver.sh -- V2 driver generation"
  TZ=America/New_York date
  echo "START=$START  FINISH=$FINISH  LIMIT=$LIMIT  MODE=$MODE  RATIO=${RATIO}"
  echo "EXCL_PARTNERS=$EXCL_PARTNERS"
  echo "DB: ${DB_ROUTE}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
echo "#START=${START//\'/} FINISH=${FINISH//\'/}"
time mysql "${MYSQL_CONN[@]}" -NB -e "$Q"
