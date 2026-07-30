# External-capability fallback policy

Skills must degrade honestly when a required external capability, credential, or network source is unavailable.

1. Check for the required capability before depending on it.
2. Use an equivalent read-only source when one is already available in scope.
3. If no equivalent exists, name the missing capability and the smallest setup action needed.
4. Continue with clearly labeled partial results when they remain useful.
5. Never invent external data, silently skip a required source, or treat a failed write as successful.
6. Never use a fallback to bypass an approval gate. Show the intended mutation and wait for approval after capability is restored.

Skill-specific instructions decide which sources are equivalent. This policy defines only the shared failure behavior.
