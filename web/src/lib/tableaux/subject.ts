// S14e: the subject of a lesson, guessed from its plan (the title, the titles of the steps, the
// objectives of the header). Simple rules, no model and no field asked to the model: nothing is
// added to a prompt. Each subject has a fixed colour (the notebooks of « Mes tableaux »).
import { plain } from "@/lib/home/mode";

export type Subject = "maths" | "physique" | "chimie" | "svt" | "histoire" | "informatique" | "lettres" | "langues" | "economie" | "autre";

export interface SubjectLook {
  id: Subject;
  label: string;
  /** The cover of the notebook (light) and its spine (strong). */
  paper: string;
  ink: string;
}

/** The fixed palette: one light cover and one strong spine per subject. */
export const SUBJECTS: readonly SubjectLook[] = [
  { id: "maths", label: "Maths", paper: "#E8E4F6", ink: "#6B5BB8" },
  { id: "physique", label: "Physique", paper: "#DDF2F3", ink: "#0E8C96" },
  { id: "chimie", label: "Chimie", paper: "#FBEFC9", ink: "#B7860B" },
  { id: "svt", label: "SVT", paper: "#F9DCE5", ink: "#C2416B" },
  { id: "histoire", label: "Histoire", paper: "#F7E3D4", ink: "#D85A30" },
  { id: "informatique", label: "Informatique", paper: "#E3EFD9", ink: "#4E7A2E" },
  { id: "lettres", label: "Lettres", paper: "#E3E8F5", ink: "#3B5B8C" },
  { id: "langues", label: "Langues", paper: "#F3E1F1", ink: "#9B4A93" },
  { id: "economie", label: "Économie", paper: "#EFE6DA", ink: "#8A6A3B" },
  { id: "autre", label: "Autre", paper: "#ECE9E0", ink: "#7A766B" },
];

export const SUBJECT_IDS: readonly Subject[] = SUBJECTS.map((s) => s.id);

export function subjectLook(id: string): SubjectLook {
  return SUBJECTS.find((s) => s.id === id) ?? SUBJECTS[SUBJECTS.length - 1];
}

// Words without accents (the text is made plain first), whole words or expressions. The order
// of the subjects settles a tie.
const WORDS: readonly [Subject, readonly string[]][] = [
  ["maths", [
    "maths", "mathematiques", "derivee", "derivees", "derivation", "integrale", "integrales", "primitive", "primitives", "fonction", "fonctions",
    "equation", "equations", "inequation", "theoreme", "pythagore", "thales", "suite", "suites", "limite", "limites", "matrice", "matrices",
    "vecteur", "vecteurs", "probabilite", "probabilites", "statistiques", "geometrie", "triangle", "polynome", "polynomes", "logarithme",
    "exponentielle", "nombres complexes", "trigonometrie", "taux d'accroissement", "algebre", "fraction", "fractions", "pourcentage",
    "pourcentages", "second degre", "recurrence", "denombrement", "arithmetique", "determinant", "espace vectoriel", "loi binomiale",
  ]],
  ["physique", [
    "physique", "vitesse", "force", "forces", "energie", "mouvement", "chute", "projectile", "trajectoire", "newton", "mecanique", "circuit",
    "tension", "courant", "resistance electrique", "onde", "ondes", "optique", "lentille", "thermodynamique", "pression", "champ magnetique",
    "electrique", "cinematique", "acceleration", "gravitation", "pendule", "tremplin", "skieur", "frottement", "frottements",
    "quantite de mouvement", "condensateur", "electromagnetisme", "relativite", "chute libre", "energie cinetique", "loi d'ohm",
  ]],
  ["chimie", [
    "chimie", "chimique", "chimiques", "molecule", "molecules", "atome", "atomes", "mole", "moles", "ph", "acide", "acides", "oxydoreduction",
    "titrage", "dosage", "liaison covalente", "ion", "ions", "stoechiometrie", "combustion", "ester", "alcane", "alcanes", "tableau periodique",
    "reaction chimique", "concentration molaire", "solvant", "catalyseur",
  ]],
  ["svt", [
    "svt", "biologie", "cellule", "cellules", "adn", "gene", "genes", "genetique", "coeur", "photosynthese", "ecosysteme", "mitose", "meiose",
    "proteine", "proteines", "enzyme", "enzymes", "immunitaire", "tectonique", "organisme", "sang", "systeme nerveux", "chromosome",
    "chromosomes", "evolution des especes", "digestion", "hormone", "hormones", "geologie",
  ]],
  ["histoire", [
    "histoire", "geographie", "guerre", "guerres", "revolution", "nazisme", "republique", "empire", "roi", "siecle", "colonisation",
    "decolonisation", "mondialisation", "napoleon", "guerre froide", "moyen age", "antiquite", "urbanisation", "totalitarisme", "shoah",
    "traite de versailles", "monarchie", "union europeenne", "geopolitique", "frise", "regime de vichy",
  ]],
  ["informatique", [
    "informatique", "algorithme", "algorithmes", "algorithmique", "python", "programmation", "boucle", "boucles", "recursivite", "tri",
    "base de donnees", "sql", "reseau de neurones", "reseaux de neurones", "cnn", "architecture", "processeur", "complexite", "graphe",
    "graphes", "arbre binaire", "machine learning", "apprentissage automatique", "javascript", "java", "pointeur", "pointeurs", "binaire",
    "deep learning", "systeme d'exploitation", "structure de donnees", "structures de donnees",
    // R2 (test of 10/12, point 35): machine learning (a lesson on boosting was « autre »)
    "boosting", "bagging", "adaboost", "xgboost", "gradient boosting", "arbre de decision", "arbres de decision", "foret aleatoire",
    "forets aleatoires", "random forest", "apprentissage supervise", "apprentissage non supervise", "classifieur", "classifieurs",
    "surapprentissage", "overfitting", "perceptron", "neurone artificiel", "neurones artificiels", "reseau de neurones", "k plus proches voisins",
    "knn", "svm", "k-means", "clustering", "regression logistique", "apprentissage par renforcement", "intelligence artificielle",
  ]],
  ["lettres", [
    "francais", "litterature", "poeme", "poesie", "roman", "figure de style", "figures de style", "metaphore", "dissertation",
    "commentaire de texte", "baudelaire", "moliere", "grammaire", "conjugaison", "philosophie", "kant", "descartes", "argumentation",
    "theatre", "orthographe",
  ]],
  ["langues", [
    "anglais", "espagnol", "allemand", "italien", "english", "present perfect", "preterit", "vocabulaire", "tenses", "verbes irreguliers",
    "past simple",
  ]],
  ["economie", [
    "economie", "economique", "ses", "marche", "offre et demande", "inflation", "pib", "chomage", "monnaie", "comptabilite", "bilan comptable",
    "entreprise", "croissance", "sociologie", "gestion", "marketing", "microeconomie", "macroeconomie",
  ]],
];

const RULES: readonly [Subject, RegExp][] = WORDS.map(([id, words]) => [
  id,
  new RegExp(`(?<![a-z0-9])(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})(?![a-z0-9])`, "g"),
]);

/** Plain text, with the ligatures spelled out (« cœur » -> « coeur »). */
function words(text: string): string {
  return plain(text).replace(/œ/g, "oe").replace(/æ/g, "ae");
}

function count(text: string, rule: RegExp): number {
  return text ? (text.match(rule) ?? []).length : 0;
}

/** What the subject is guessed from: the header of a lesson (other fields are ignored). */
export interface SubjectSource {
  title?: unknown;
  plan?: unknown;
  objectifs?: unknown;
}

const TITLE_WEIGHT = 3;

/** The subject of a lesson: the words of its title count three times those of its plan. */
export function guessSubject(header: SubjectSource | null | undefined): Subject {
  const title = words(typeof header?.title === "string" ? header.title : "");
  const plan = Array.isArray(header?.plan) ? header.plan.map((p) => (typeof (p as { title?: unknown })?.title === "string" ? (p as { title: string }).title : "")) : [];
  const goals = Array.isArray(header?.objectifs) ? header.objectifs.filter((o): o is string => typeof o === "string") : [];
  const rest = words([...plan, ...goals].join(" . "));
  let best: Subject = "autre";
  let top = 0;
  for (const [id, rule] of RULES) {
    const score = TITLE_WEIGHT * count(title, rule) + count(rest, rule);
    if (score > top) {
      top = score;
      best = id;
    }
  }
  return best;
}
