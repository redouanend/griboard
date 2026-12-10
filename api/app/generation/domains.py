"""L1: the symbol domains of a lesson, chosen without any model call.

The prompt keeps a fixed index (base files `general`, `genie-civil`, the `pictos` line); the
detailed list of a domain file (`api/app/scenario/symbols/<domain>.json`) is added only to the
lessons of that domain. The subject (« matière ») is guessed from what the lesson already
knows: the statement read, the title of the document, the course text (its start), the mode.
A subject gives one or two domains; unknown: none; mixed (several subjects close): the best
domains, two at most. A domain without its file is dropped (only the prompt changes: every
`lib:` name stays valid at validation, the whole library is always loaded).
"""

import re
import unicodedata
from dataclasses import dataclass

MAX_DOMAINS = 2
SOURCE_CHARS = 4000  # only the start of a course text counts (a long text would drown the rest)
# a subject is kept when its score reaches this share of the best one (else: not mixed)
MIXED_SHARE = 0.5


@dataclass(frozen=True)
class Subject:
    domains: tuple[str, ...]  # file stems, the first is the main one
    # word starts, lower case without accents; 4 letters or fewer: whole words
    words: tuple[str, ...]


def _words(text: str) -> tuple[str, ...]:
    return tuple(w.strip() for w in text.split(";") if w.strip())


# subject -> domains (file name = domain) and the words that show it, separated by `;`
SUBJECTS: dict[str, Subject] = {
    "electricite": Subject(
        ("electricite",),
        _words(
            "circuit; resistan; condensateur; bobine; inductance; tension; intensite; courant "
            "electrique; ohm; kohm; kω; µf; dipole; diode; transistor; generateur; electri; "
            "electronique; moteur a courant; transformateur; amplificateur; rc; rlc; loi des "
            "mailles; loi des noeuds"
        ),
    ),
    "automatique": Subject(
        ("electricite", "maths-info-eco"),
        _words(
            "retour d'etat; boucle fermee; boucle ouverte; fonction de transfert; asservissement; "
            "correcteur; placer les poles; poles; automatique"
        ),
    ),
    "mecanique": Subject(
        ("mecanique-si",),
        _words(
            "poutre; appui; moment flechissant; effort tranchant; pont; treillis; kn; ressort; "
            "poulie; engrenage; levier; solide; statique; resistance des materiaux; rdm; piston; "
            "vilebrequin; mecanique"
        ),
    ),
    "physique": Subject(
        ("physique", "mecanique-si"),
        _words(
            "chute; vitesse; acceleration; trajectoire; lance; projectile; pesanteur; gravit; "
            "frottement; onde; optique; lentille; lumiere; energie cinetique; energie "
            "potentielle; thermodynamique; pression; physique; pendule; newton"
        ),
    ),
    "chimie": Subject(
        ("chimie",),
        _words(
            "molecule; reaction chimique; reactif; equilibrer; combustion; titrage; ph; pka; "
            "acide; base forte; soude; mol/l; mol; atome; ion; oxydo; chimi; methane; burette; "
            "concentration; solution aqueuse"
        ),
    ),
    "biologie": Subject(
        ("svt", "medecine"),
        _words(
            "cellule; glycemie; insuline; glucagon; adn; gene; enzyme; photosynthese; biolog; "
            "svt; organisme; hormone; mitose; meiose; ecosysteme; evolution des especes"
        ),
    ),
    # B0g (DECISIONS 09/12 22 h 40): a lesson of medicine gets SVT too (cells, organs, blood:
    # the symbols of biology), an exception to the cap of 18 000 tokens (≈ 20 700 together)
    "medecine": Subject(
        ("medecine", "svt"),
        _words(
            "patient; anatomi; coeur; cardiaque; pathologi; medicament; diagnostic; symptome; "
            "medecin; medical; infirmi; pharmaco; sang; poumon; rein; systeme nerveux; neurone; "
            "fracture; squelette"
        ),
    ),
    "maths": Subject(
        ("maths-info-eco",),
        _words(
            "equation; fonction; derivee; integrale; primitive; suite; probabilit; matrice; "
            "limite; geometri; triangle; vecteur; theoreme; polynome; statistique; tableau de "
            "variations; tangente; logarithme; exponentielle; denombrement; mathemat; resoudre; "
            "cylindr; cone; rayon; aire; volume; cercle"
        ),
    ),
    "informatique": Subject(
        ("informatique", "maths-info-eco"),
        _words(
            "algorithm; programmation; langage de programmation; code; python; java; boucle for; "
            "boucle while; variable informatique; base de donnees; sql; reseau de neurones; "
            "neurones artificiels; retropropagation; gradient descent; descente de gradient; "
            "machine learning; apprentissage automatique; intelligence artificielle; learning "
            "rate; couche cachee; informatique; binaire; complexite; tri; graphe; pile; file "
            "d'attente; reseau informatique"
        ),
    ),
    "economie": Subject(
        ("maths-info-eco", "commerce"),
        _words(
            "offre; la demande; marche; prix; taxe; surplus; perte seche; elasticite; pib; "
            "inflation; chomage; croissance economique; econom; monnaie; banque centrale; "
            "consommateur; producteur"
        ),
    ),
    "commerce": Subject(
        ("commerce",),
        _words(
            "entreprise; client; vente; marketing; comptab; bilan; compte de resultat; marge; "
            "chiffre d'affaires; fournisseur; stock; facture; tva; gestion; management; commerc; "
            "seuil de rentabilite; tresorerie"
        ),
    ),
    "lettres": Subject(
        ("humanites",),
        _words(
            "metaphore; comparaison; poeme; poesie; fable; roman; commentaire; dissertation; "
            "auteur; litterat; la fontaine; figure de style; theatre; personnage; narrat; "
            "grammaire; conjugaison; philosoph"
        ),
    ),
    "histoire-geo": Subject(
        ("humanites",),
        _words(
            "guerre; revolution; empire; royaume; siecle; histoire; historique; capitale; carte; "
            "pays; continent; geograph; frontiere; colonisation; traite; alliance; republique; "
            "monarchie"
        ),
    ),
    "arts": Subject(
        ("humanites",),
        _words("musique; notes; portee musicale; ronde; croche; solfege; peinture; tableau d'art"),
    ),
}


def normalize(text: str) -> str:
    """Lower case without accents (œ -> oe), spaces squeezed."""
    text = text.lower().replace("œ", "oe").replace("æ", "ae").replace("’", "'")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text)


WHOLE = 4  # words this short are whole words (a plural `s` allowed): `ph` is not `phrase`


def _pattern(word: str) -> str:
    word = normalize(word)  # `µ` (micro sign) becomes the Greek `μ`, as in the text
    end = r"s?(?![a-z0-9])" if len(word) <= WHOLE else ""
    return r"(?<![a-z0-9])" + re.escape(word) + end


_PATTERNS = {name: [_pattern(w) for w in subject.words] for name, subject in SUBJECTS.items()}


def subject_scores(text: str) -> dict[str, int]:
    """subject -> number of its words found in `text` (normalized); only subjects found."""
    norm = normalize(text)
    scores = {}
    for name, patterns in _PATTERNS.items():
        n = sum(1 for p in patterns if re.search(p, norm))
        if n:
            scores[name] = n
    return scores


def choose_domains(
    statement: str,
    title: str = "",
    source: str = "",
    mode: str = "",
    available: list[str] | None = None,
) -> tuple[str, ...]:
    """The symbol domains (file stems) of a lesson: two at most, none when the subject is
    unknown. `available`: the domain files present (others dropped); None: no filter."""
    # the statement and the title say the subject; the course text helps (only its start)
    text = f"{title}\n{statement}\n{title}\n{statement}\n{source[:SOURCE_CHARS]}"
    if mode == "notion" and not statement.strip():
        text = f"{title}\n{source[:SOURCE_CHARS]}"
    scores = subject_scores(text)
    if not scores:
        return ()
    best = max(scores.values())
    kept = sorted(
        (name for name, n in scores.items() if n >= best * MIXED_SHARE),
        key=lambda name: (-scores[name], name),
    )
    # each subject's domains, its main domain first; mixed subjects: the main domains first
    weight: dict[str, float] = {}
    for name in kept:
        for rank, domain in enumerate(SUBJECTS[name].domains):
            if available is not None and domain not in available:
                continue
            weight[domain] = weight.get(domain, 0) + scores[name] / (1 + rank)
    ranked = sorted(weight, key=lambda d: (-weight[d], d))
    return tuple(ranked[:MAX_DOMAINS])
