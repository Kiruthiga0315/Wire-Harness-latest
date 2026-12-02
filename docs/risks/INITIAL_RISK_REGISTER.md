# Initial risk register

| Risk | Initial priority | Evidence | Future verification or decision |
|---|---|---|---|
| Mock values used as quality decisions | Critical | Live upload triggers a recipe-only mock evaluator; demo report blends mock and measured values | Factory quality and product owner approve the migration; verify real verdicts are traceable to image evidence |
| Uncalibrated lengths accepted as dimensions | Critical | Graph returns pixels; reports annotate pixel units; no approved calibration target identified | Camera intrinsics, board plane and independent traceable metrology across view, plus signed uncertainty/tolerance allocation |
| Endpoint mistaken for physical terminal | High | Graph derives endpoints from degree, detector weights unsupported | Compare annotated terminal classes and counts under clipping, glare and occlusion |
| Ambiguous masks/topology | High | Inverted Otsu assumes dark objects; dark pins, shadows, border-connected harness and intersections may alter graph | Evaluate controlled fixtures, candidate marking and review paths for unresolved segments |
| Incorrect tape or sticker results | High | Broad ROI colour bins, no dark-blue class or sticker detection | Factory-approved samples, views, color targets, lighting and signed class criteria |
| Dataset leakage or wrong reference pairing | High | Repeated layouts, visually similar bursts and no verified specimen grouping | Confirm unit + recipe + capture-session identities, audit splits and reference provenance |
| Demo seed overwrites checkpoint edits | High | Startup resets CP seed fields and enabled status; missing CP rows recreated | Verify restart semantics before promoting a recipe into production storage |
| Runtime reproducibility and dependency exposure | High | Windows bundle fails on macOS, ESLint absent, npm reports four audit findings | Establish supported clean runtimes, address audit findings separately and recover lint |
| Operator workflow regression | Medium | React build passes; browser workflows and visuals lack automated coverage | Add workflow characterization before touching page behavior; compare protected hashes every phase |
| Evidence reproducibility and retention | High | Reports regenerated on demand, second-resolution report IDs, no history implementation | Decide evidence identifiers, version binding, durable history, retention and operator access |
| Exposure of factory assets and people | High | Archive sample includes factory layout and people | Follow authorized handling and distribution, keep original ZIPs outside source control |

## Phase 00.1 consolidation update

Live and Reports route through image-backed evidence. The legacy demo verdict HTTP workflows return 410 in the station API, with prior contracts retained for test-only characterization. The native launcher no longer selects the Windows interpreter on macOS/Linux. ESLint and previously reported frontend audit findings remain open. The demo checkpoint seed still resets its CP rows, and factory calibration and authoritative history remain unresolved.
