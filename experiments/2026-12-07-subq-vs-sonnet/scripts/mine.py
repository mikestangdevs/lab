"""Mine merged bug-fix PRs (merged >= 2026-09-01) with linked issues and test changes."""
import json, subprocess, sys, re
REPOS = sys.argv[1].split(",")
Q = """query($owner:String!,$name:String!,$cursor:String){repository(owner:$owner,name:$name){
 stargazerCount
 pullRequests(states:MERGED, orderBy:{field:UPDATED_AT,direction:DESC}, first:50, after:$cursor){
  pageInfo{hasNextPage endCursor}
  nodes{number title mergedAt url baseRefName mergeCommit{oid} labels(first:10){nodes{name}}
   closingIssuesReferences(first:3){nodes{number title url labels(first:10){nodes{name}}}}
   files(first:60){totalCount nodes{path additions deletions}}}}}}"""
out = []
for full in REPOS:
    owner, name = full.split("/")
    cursor = None
    for page in range(4):
        args = ["gh", "api", "graphql", "-f", f"query={Q}", "-F", f"owner={owner}", "-F", f"name={name}"]
        if cursor: args += ["-F", f"cursor={cursor}"]
        p = subprocess.run(args, capture_output=True, text=True)
        if p.returncode:
            print(full, "ERR", p.stderr[:200], file=sys.stderr); break
        d = json.loads(p.stdout)["data"]["repository"]
        prs = d["pullRequests"]
        stop = False
        for pr in prs["nodes"]:
            if not pr["mergedAt"] or pr["mergedAt"] < "2026-09-01":
                continue
            files = pr["files"]["nodes"]
            py = [f for f in files if f["path"].endswith(".py")]
            tests = [f for f in py if re.search(r"(^|/)tests?/|test_[^/]*\.py$|_test\.py$", f["path"])]
            src = [f for f in py if f not in tests and not f["path"].startswith(("docs/", "doc/", "examples/", "benchmarks/"))]
            if not tests or not src: continue
            srcl = sum(f["additions"] + f["deletions"] for f in src)
            iss = pr["closingIssuesReferences"]["nodes"]
            labels = [l["name"] for l in pr["labels"]["nodes"]] + [l["name"] for i in iss for l in i["labels"]["nodes"]]
            bugish = bool(re.search(r"\bfix|bug|regression|incorrect|wrong|crash|error", pr["title"], re.I)) or any(re.search("bug|regression", l, re.I) for l in labels)
            if not bugish: continue
            out.append({"repo": full, "stars": d["stargazerCount"], "pr": pr["number"], "url": pr["url"], "title": pr["title"],
                        "merged": pr["mergedAt"], "merge_sha": (pr["mergeCommit"] or {}).get("oid"), "issues": [i["url"] for i in iss],
                        "issue_titles": [i["title"] for i in iss], "labels": labels,
                        "n_src": len(src), "src_lines": srcl, "n_test": len(tests), "files_total": pr["files"]["totalCount"],
                        "src": [f["path"] for f in src], "tests": [f["path"] for f in tests]})
        oldest = min((p_["mergedAt"] or "9") for p_ in prs["nodes"]) if prs["nodes"] else ""
        if not prs["pageInfo"]["hasNextPage"]: break
        cursor = prs["pageInfo"]["endCursor"]
        # updated-at ordering: keep a few pages
    print(full, "done", sum(1 for o in out if o["repo"] == full), file=sys.stderr)
json.dump(out, sys.stdout, indent=1)
