# UI and accessibility review

The application uses the current local UI skill, Unslop revision `620163eedb3529d9cd23a3994ed8d287d06f760d`, Clean Slop, Humanizer and UI Skills 0.2.4. The selected CLI guides were baseline-ui, fixing-accessibility and fixing-motion-performance. Their framework suggestions were applied within the established static HTML/CSS/native-control stack rather than introducing a new framework. [UI-SPEC.md](UI-SPEC.md) records the direction and tokens.

## What was exercised

The local app was tested through the CUA browser tool. A separate development-only harness ran a programmatic event matrix inside a real browser; that matrix is not presented as 63 manual clicks. It checked all 63 policy/target combinations and 189 source-threshold cells, all 75 case IDs, three source filters, three outcome filters, long empty search, case selection, the all-abstain state, mixture corners and the authored confident-mistake/reset paths.

Native desktop checks separately exercised policy radios, keyboard target changes, source presets, case loading/filtering and M50 selection, authored reveal/reset and infinite-cutoff behavior. Root independently tested actual browser viewports at 1440, 768 and 390 pixels. Document width matched each viewport. At 390 pixels and 200% text, all seven disclosures and all 75 cases remained usable with document width 390.

The native source-mixture download was parsed: fixed rank at 20%, weights 0.1/0.1/0.8, observed failure 0.348, retention 0.9173493395493396 and worst-source failure 0.4. Moving the MATH slider to its endpoint produced weights 0/0/1; balanced reset restored equal weights. Root confirmed replay pause stops playback. Filtering, empty search, authored reveal and reset worked.

The shared text/edit tools were checked at phone width with 200% text. Source, Save, Download and Cancel stayed within the viewport. Source Styles selected this page’s own Sora stylesheet. Back was visible, Shift+Tab reached Back, and Back/Cancel restored a working policy control. Toolbar targets measured 44 pixels; their SVG icons measured 14 pixels rather than collapsing to zero. Browser-copy editing does not alter the hosted study results.

## Issues found and corrected

- The primary-result grid expanded to 402.20 pixels at phone/200% text. Grid children now have a zero minimum width, the status can wrap, and its enlarged phone size was reduced. The fresh native check reported 390/390 without hiding overflow.
- Expanded tables lacked a keyboard focus target. Every table scroller and horizontally scrollable figure now has a focusable, named region. Root confirmed ArrowRight changes a table’s horizontal scroll position.
- A hosted native 200% check exposed the lower edge of the unfocused skip link: its fixed negative offset was shorter than the enlarged link. The link now translates by its own full height plus a margin and returns visibly on focus.
- The heading’s line break could merge its words in an accessible name during editing. Literal whitespace now separates them.
- An axe scan during the decorative opening fade measured transient blended colors below contrast thresholds. The opening fade was removed. Explanatory replay and the user-driven mixture marker remain; text is stable from first paint.
- A separate phone screenshot review found the source triangle’s right label cut off by a scroll viewport. That figure now fits its container, uses B/Q/M corner markers and a wrapping HTML legend. Its full source names and source weights remain visible at enlarged text.
- SVG text was initially at risk of scaling twice. Chart viewports enlarge with the text setting while SVG label coordinates retain their own scale, so the figure grows as one object. It scrolls within its named region rather than stretching the document.

## Accessibility evidence and limits

Axe-core scans cover the initial loaded application, expanded disclosures, enlarged text and source dialog. Final results are recorded with the delivery quality artifacts. Automated findings are not a spoken screen-reader audit. Native accessibility snapshots exposed controls, radios, headings, table headers, status messages and SVG names. Actual VoiceOver speech, physical-device behavior, all rich-text commands, rendered print/PDF output and OS-level reduced-motion activation were not manually tested.

Measured text contrast on the main background: ink 12.277:1, muted 6.075:1 and accent 5.407:1. White on ink is 12.885:1. Charts use labels, shape/line patterns and exact tables rather than color alone. Failure and empty output are explicitly different states. The source score and nominal target are never labeled as an individual-answer correctness probability.

Native Save was followed by a successful policy change and reset. The actual HTML download was inspected: it includes this page’s stylesheet and rendered count-level content, with no scripts. It is a static snapshot; interactive replay and the relative font files are not bundled.

The primary evidence-request error fixture disables evidence-dependent controls, exposes retry and a saved JSON link, and leaves the authored exercise usable. The error is local development behavior, not a production incident. Keyboard users receive focus outlines and native controls. Replay is finite and stops on pause, completion, offscreen, hidden tab or reduced-motion preference. No background inference, endless animation loop or paid service is used.

## Visual and prose pass

The page has one main policy chart, a separate source-mixture triangle, compact source failure bars, a training-allocation figure, a source-native repeated-calibration plot and exportable scientific figures. Tables and method details stay available through disclosures. A separate rendered review caught an ambiguous failure-axis label and a target label under the floating toolbar. The axis now says “Average output failure,” distinct from the worst-source metric, and the target label sits at the rule’s left edge. “Released labels used” clarifies that no fresh annotation work was claimed. The site presents the failed extension target immediately, labels the fictional exercise and distinguishes reweighting from new evidence. New application code was formatted for reading; scientific frozen files were left byte-for-byte intact. No random spacing, fabricated success, invented work duration or imitation of a professor’s website was added.

The first official PageSpeed report scored 98 for mobile performance and 100 for desktop, with all three other categories at 100. It flagged an unnecessary border-color transition when the default Balanced button became selected. Button color transitions were removed; explanatory SVG motion remains. A fresh report on the corrected deployed assets is recorded below and in the README.

Private screenshots and browser harness reports stay outside the public repository. Public CI, asset-hash checks and official mobile/desktop PageSpeed results are delivery evidence and are recorded after publication, separately from the local checks.

## Final measured report

Official PageSpeed report `nh05kxcgi270rsrzsoky9x`, captured 2026-11-28 at 01:43:43 UTC with Lighthouse 13.6.0, measured application commit `05607bf2533dc4f1bb56387da391e17b58e72a33`. Mobile scored 99/100/100/100 and desktop 100/100/100/100 for performance/accessibility/best practices/SEO. The prior non-composited-animation diagnostic was absent. Mobile FCP/LCP were 945 ms, TBT 0 and CLS 0; desktop FCP/LCP were 271 ms, TBT 0 and CLS 0.002. Speed Index was 3,684 ms mobile and 428 ms desktop. The remaining cache-lifetime recommendation concerns assets served with `max-age=600` on Pages. No field data was available.

The later skip-link correction is recorded separately at `bd7f6fa24c53cf6563d445c7cfabf92a542b7d8d`, with successful CI/Pages run 46094622411. A native hosted desktop check saw the unfocused link end at y = −16 px and the application at 100% text with document width matching its viewport. Scientific and site asset hashes were verified after publication; private numerical and browser proofs remain outside the public repository. See the README for report and deployment links.
