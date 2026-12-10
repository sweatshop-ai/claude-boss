#!/bin/bash
while read r; do
  f=prs/$(echo $r|tr / _).json
  n=$(gh pr list --repo $r --state merged --limit 1 --json number -q 'length' 2>/dev/null)
  [ "$n" = "1" ] || continue
  gh pr list --repo $r --state merged --limit 250 --json number,title,createdAt,mergedAt,additions,deletions,changedFiles,headRefName,comments > $f.1 2>$f.err || { echo FAIL $r; head -c 200 $f.err; }
  gh pr list --repo $r --state merged --limit 250 --json number,commits > $f.2 2>>$f.err || echo FAIL2 $r
done < repos.txt
