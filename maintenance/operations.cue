package maintenance

policy: {
 primary: "OpenPE"
 crossCheck: "KiCad"
 recordBeforeFallback: true
 protectOriginal: true
}
#Issue: {
 kind: "workflow" | "geometry" | "capability" | "runtime"
 command: string & !=""
 observation: string & !=""
 evidence: string & !=""
 next: string & !=""
 state: "open" | "verified"
 if state=="verified" {regression: string & !=""}
}
issues: [string]: #Issue
issues: {
 bypass: {
  kind: "workflow"
  command: "layout.drag / layout.fill"
  observation: "Six Python-only edits bypassed native editing. Two lost connectivity. This is not an OpenPE bug."
  evidence: "maintenance/edits.json"
  next: "Remain on native edit commands. Rerun the same six cases before claiming equivalence."
  state: "open"
 }
 refill: {
  kind: "geometry"
  command: "layout.fill"
  observation: "Flyback zone copper differs by geometric XOR. Electrical equivalence is unknown."
  evidence: "maintenance/parity.json"
  next: "Inspect PGND and SGND thermal relief, clearance and connectivity before accepting either result."
  state: "open"
 }
}
