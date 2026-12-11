"""B0e: the version of the legal texts (CGU, CGV, privacy policy) kept with each consent.

Change it with the texts (web/src/lib/legal/texts.tsx says the same version): an account created
or a purchase made after the change keeps the new version.
"""

# B0e "2026-12-09"; B0g "2026-12-10" (age box, first name, inactive accounts, backups);
# D2 version 3: CGU §3 (« pour commencer, une fois par personne ») and §6 (course text kept 30
# days, V1). An account that accepted an older version accepts this one once (`cgu_a_accepter`).
# R22 version 4: §6 « Un cours » (its text and plan kept 30 days after its last use).
TERMS_VERSION = "2026-12-11-v4"

# D3 (DECISIONS 11/12 02 h 15): a lesson (POST /generation/fil) or the page « Mon examen »
# (POST /examen…) is refused (409, code `cgu`) to an account that has not accepted this version;
# the site opens « Les CGU ont changé », then tries again. CGV: never asked again.
TERMS_TO_ACCEPT = "Les CGU ont changé : accepte-les pour continuer."


def terms_accepted(version: str | None) -> bool:
    return version == TERMS_VERSION
