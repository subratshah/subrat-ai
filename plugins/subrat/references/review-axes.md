# Standards and specification review axes

## Invocation
Resolve repository standards and authoritative specification sources once, then run both axes independently when evidence exists.

## Standards axis
Report documented-standard violations with the exact source path and rule. Apply the smell baseline as judgement calls, suppress tool-enforced concerns, and let repository standards override the baseline.

## Spec axis
Report missing or partial requirements, unrequested scope, and behavior that appears implemented incorrectly. Quote the authoritative requirement. If no spec is available, return `no spec available` without inventing one.

## Smell baseline
- Mysterious Name — rename an unclear concept.
- Duplicated Code — consolidate the repeated logic shape.
- Feature Envy — move behavior toward the data it uses.
- Data Clumps — group fields that repeatedly travel together.
- Primitive Obsession — model a domain concept explicitly.
- Repeated Switches — centralize repeated type branching.
- Shotgun Surgery — gather one logical change into one module.
- Divergent Change — split unrelated reasons to edit one module.
- Speculative Generality — remove unsupported flexibility.
- Message Chains — hide navigation behind a meaningful interface.
- Middle Man — remove delegation that adds no leverage.
- Refused Bequest — replace unsuitable inheritance with composition.

## Result contract
Return separately labelled Standards and Spec packets. A cross-axis duplicate may be linked, but each axis retains its conclusion and severity: no cross-axis severity reranking. Render both as labelled subsections inside `Issues/Recommendations`.
