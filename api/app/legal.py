"""B0e: the version of the legal texts (CGU, CGV, privacy policy) kept with each consent.

Change it with the texts (web/src/lib/legal/texts.tsx says the same version): an account created
or a purchase made after the change keeps the new version.
"""

# B0e "2026-12-09"; B0g "2026-12-10" (age box, first name, inactive accounts, backups);
# D2 version 3: CGU §3 (« pour commencer, une fois par personne ») and §6 (course text kept 30
# days, V1). An account that accepted an older version accepts this one once (`cgu_a_accepter`).
TERMS_VERSION = "2026-12-10-v3"
