# Round contract

Use an ignored local report. Example for a live PR with no required CI checks (dummy IDs):

```json
{"current":["main","head","merge-base"],"live":true,"checks":"not-required","reviews":[
 {"role":"A","agent":"one","comparison":["main","head","merge-base"],"complete":true,"published":true,"findings":[]},
 {"role":"B","agent":"two","comparison":["main","head","merge-base"],"complete":true,"published":true,"findings":[]}
]}
```

Use real full commit IDs and distinct runtime agent IDs. Store target tip, actual assignments, criteria, CI evidence and links alongside the record. Set complete only after full coverage, prior rechecks, confirmed assignment and no unknown required evidence. Include all unresolved finding IDs. Set published only after GitHub readback. Set checks to passed only for current required checks or not-required after confirming none. For local drafts use live=false. The gate checks consistency of reported facts. It does not authenticate evidence or contact GitHub.
