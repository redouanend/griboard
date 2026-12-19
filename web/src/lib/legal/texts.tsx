// B0e: the legal texts (mentions légales, CGU, CGV, confidentialité), in plain French. DRAFTS
// to be read again by a lawyer (ACTIONS « Juridique avant d'encaisser »): the developer mode
// (?dev=1) shows a banner saying so. The facts that Redouane fills (publisher, address, contact,
// consumer mediator) come from the API (`GET /legal`, settings LEGAL_*), never written here.
// Words to avoid (avenant n°1 with Emilie): see `FORBIDDEN_WORDS`, checked by the tests.
import type { ReactNode } from "react";

import { apiPath } from "@/lib/api";
import { billingOf, DEFAULT_GRID, euros, OFFRES, PERIODES, type Grid } from "@/lib/offers/offers";
import { VAT_LINE } from "@/lib/paiement/paiement";

/** The version kept with each consent (api/app/legal.py says the same version). D2: version 3,
 * accepted once more by each account that accepted an older one (TermsGate). R22: version 4
 * (§6, « Un cours »: its text and plan kept 30 days after its last use). */
export const LEGAL_VERSION = "2026-12-11-v4";
export const LEGAL_NUMBER = 4;
export const LEGAL_DATE = "11 décembre 2026";
/** P1: the privacy policy has its own version (the microphone said plainly): information, not
 * a contract, so nothing is accepted again (the CGU keep LEGAL_VERSION). */
// R22 (5): « Un cours » kept 30 days after its last use; A2 (6): the reminders by e-mail, the
// lesson in progress kept 5 days to be resumed; MIC1 (7): on iPhone and iPad the recording goes
// to Mistral (the browser's recognition is not used there)
export const PRIVACY_NUMBER = 7;
export const PRIVACY_DATE = "19 décembre 2026";
/** A2: the paragraph of the policy on the reminders (`#rappels`). */
export const REMINDERS_ANCHOR = "rappels";
/** P1: the paragraph of the policy on the microphone (linked from the lesson, once). */
export const MIC_ANCHOR = "micro";
export const MIC_PRIVACY_HREF = `/confidentialite#${MIC_ANCHOR}`;

/** The version line of a legal page (the privacy policy has its own). */
export function versionLine(doc: LegalDoc): string {
  return doc === "confidentialite" ? `Version ${PRIVACY_NUMBER} du ${PRIVACY_DATE}` : `Version ${LEGAL_NUMBER} du ${LEGAL_DATE}`;
}

export type LegalDoc = "mentions-legales" | "cgu" | "cgv" | "confidentialite";

export const LEGAL_LINKS: readonly { doc: LegalDoc; label: string }[] = [
  { doc: "mentions-legales", label: "Mentions légales" },
  { doc: "cgu", label: "CGU" },
  { doc: "cgv", label: "CGV" },
  { doc: "confidentialite", label: "Confidentialité" },
];

/** Avenant n°1: never in the texts of the offers (DECISIONS « Packs et avenant n°1 »). */
export const FORBIDDEN_WORDS = ["parcours", "programme", "carnet", "fiche de révision", "dossier de révision"] as const;

export interface Facts {
  version: string;
  editeur: string;
  siren: string;
  adresse: string;
  contact: string;
  mediateur_nom: string;
  mediateur_coordonnees: string;
  hebergement: string;
}

export const NO_FACTS: Facts = {
  version: LEGAL_VERSION,
  editeur: "",
  siren: "131 805 814",
  adresse: "",
  contact: "contact@griboard.fr",
  mediateur_nom: "",
  mediateur_coordonnees: "",
  hebergement: "Londres (Royaume-Uni)",
};

export function readFacts(raw: unknown): Facts {
  const b = (raw ?? {}) as Record<string, unknown>;
  const out = { ...NO_FACTS };
  for (const key of Object.keys(out) as (keyof Facts)[]) {
    if (typeof b[key] === "string") out[key] = b[key] as string;
  }
  return out;
}

export async function fetchFacts(fetcher: typeof fetch = fetch): Promise<Facts> {
  try {
    const res = await fetcher(apiPath("legal"), { cache: "no-store" });
    return res.ok ? readFacts(await res.json()) : NO_FACTS;
  } catch {
    return NO_FACTS;
  }
}

/** A fact not filled yet: said plainly (never an empty sentence). */
export function fact(value: string, missing: string): string {
  return value.trim() || `[${missing} : à compléter]`;
}

export interface Processor {
  name: string;
  country: string;
  purpose: string;
}

/** Who handles data for Griboard (sub-processors), where, and what for. */
export const PROCESSORS: readonly Processor[] = [
  { name: "Anthropic", country: "États-Unis", purpose: "écrire les leçons et les réponses du tuteur (modèles Claude) à partir de ta demande et de tes questions" },
  { name: "Google", country: "États-Unis et Union européenne", purpose: "la voix de Gribou et certains modèles (Gemini), la connexion avec Google" },
  { name: "Speechify", country: "États-Unis", purpose: "la voix du tuteur (le texte dit à voix haute)" },
  { name: "Mistral AI", country: "France", purpose: "comprendre ce que tu dis au micro quand ton navigateur ne le fait pas lui-même (Firefox, Brave, iPhone et iPad, ou si sa reconnaissance échoue) : transcription de l'enregistrement en texte" },
  { name: "Stripe", country: "Irlande et États-Unis", purpose: "le paiement des offres (ta carte n'arrive jamais chez Griboard), les factures" },
  { name: "Resend", country: "États-Unis (envoi depuis l'Irlande)", purpose: "envoyer les e-mails de connexion, de paiement et les rappels, et transmettre tes signalements à l'équipe" },
  { name: "OVH", country: "France (serveur indiqué dans les mentions légales)", purpose: "héberger le site, l'API et la base de données" },
];

export interface Cookie {
  name: string;
  purpose: string;
  life: string;
}

/** The only cookies of Griboard: all necessary (no audience measure, no advertising). */
export const COOKIES: readonly Cookie[] = [
  { name: "gb_session", purpose: "te garder connecté", life: "30 jours" },
  { name: "gb_csrf", purpose: "protéger tes actions contre les requêtes envoyées par un autre site", life: "30 jours" },
  { name: "gb_appareil", purpose: "reconnaître ce navigateur (une seule offre d'essai par appareil, limites contre les abus)", life: "400 jours" },
  { name: "gb_oauth", purpose: "vérifier le retour de la connexion avec Google", life: "15 minutes" },
];

const p = (key: string, children: ReactNode) => <p key={key}>{children}</p>;

function section(id: string, title: string, ...body: ReactNode[]): ReactNode {
  return (
    <section key={id} id={id}>
      <h2>{title}</h2>
      {body}
    </section>
  );
}

const mail = (f: Facts) => {
  const to = fact(f.contact, "e-mail de contact");
  return f.contact.trim() ? <a href={`mailto:${f.contact.trim()}`}>{to}</a> : to;
};

const publisher = (f: Facts) => `${fact(f.editeur, "nom de l'entrepreneur")}, entrepreneur individuel (micro-entreprise)`;

function mentions(f: Facts): ReactNode[] {
  return [
    section("editeur", "Éditeur",
      p("a", <>Griboard (griboard.fr) est édité par {publisher(f)}, SIREN {f.siren}.</>),
      p("b", <>Adresse : {fact(f.adresse, "adresse")}. Contact : {mail(f)}.</>),
      p("c", <>Directeur de la publication : {fact(f.editeur, "nom de l'entrepreneur")}.</>),
      p("d", VAT_LINE + "."),
    ),
    section("hebergeur", "Hébergeur",
      p("a", <>OVH SAS, 2 rue Kellermann, 59100 Roubaix, France. Serveur situé à {f.hebergement}.</>),
    ),
    section("ia", "Contenus générés par une intelligence artificielle",
      p("a", "Les leçons, les dessins au tableau, les réponses et les voix de Griboard sont produits automatiquement par des modèles d'intelligence artificielle. Ils peuvent contenir des erreurs : vérifie ce qui compte (un calcul, une date, une définition) avec ton cours ou ton professeur. Griboard ne remplace pas un enseignant."),
    ),
    section("propriete", "Propriété intellectuelle",
      p("a", "Le site, son nom, Gribou et ses dessins appartiennent à l'éditeur. Les documents que tu déposes restent à toi."),
      p("b", "Voix de secours : Pocket TTS (Kyutai), sous licence CC-BY 4.0."),
    ),
  ];
}

function cgu(f: Facts, grid: Grid): ReactNode[] {
  return [
    section("objet", "1. Ce qu'est Griboard",
      p("a", "Griboard est un tuteur en ligne : il explique au tableau, à voix haute, ce que tu lui demandes (un exercice, une notion, ton document), s'arrête pour te faire chercher et répond à tes questions. Ces conditions générales d'utilisation (CGU) disent comment l'utiliser ; les conditions générales de vente (CGV) disent comment acheter des minutes."),
    ),
    section("acces", "2. 15 ans et plus, avec un compte",
      p("a", "Griboard est réservé aux personnes de 15 ans et plus. En créant ton compte, tu déclares avoir 15 ans ou plus ; un compte ouvert par une personne plus jeune sera effacé."),
      p("b", "Un compte est demandé dès la première leçon : avec Google, ou avec un lien de connexion reçu par e-mail. Un compte par personne ; garde l'accès à ton e-mail pour toi."),
    ),
    section("gratuit", "3. L'offre gratuite, en minutes",
      p("a", `Le temps de leçon se compte en minutes de leçon, ramenées à la vitesse normale (une minute en vitesse ×2 compte deux minutes). Pour commencer, des minutes sont offertes une fois par personne (${grid.gratuit.offertes} minutes), puis ${grid.gratuit.semaine} minutes par semaine (le lundi à 0 h, heure de Paris). Une offre d'essai par adresse e-mail et par appareil. Une leçon commencée va toujours jusqu'au bout.`),
    ),
    section("ia", "4. Une intelligence artificielle, qui peut se tromper",
      p("a", "Les leçons et les réponses sont générées automatiquement par des modèles d'intelligence artificielle. Elles peuvent contenir des erreurs ou des approximations : vérifie ce qui compte avec ton cours ou ton professeur. Griboard ne donne aucun conseil médical, juridique ou financier."),
      p("b", <>Une erreur, un contenu choquant ? Utilise « Signaler un problème » (menu « ⋯ » de la leçon, ou la carte de fin) ou écris à {mail(f)}.</>),
    ),
    section("usage", "5. Ce qui est interdit",
      p("a", "Demander un contenu illicite, haineux, sexuel, violent, ou des instructions dangereuses ; déposer un document que tu n'as pas le droit d'utiliser ; contourner les limites (comptes multiples, robots) ; essayer de faire dire au tuteur autre chose que la leçon. Une demande interdite est refusée poliment, sans décompter de minutes. En cas d'abus, le compte peut être suspendu."),
    ),
    section("documents", "6. Tes documents et tes tableaux",
      p("a", "Les documents que tu déposes servent seulement à tes leçons : ils sont lus puis oubliés au bout d'une heure sans activité. Quand tu choisis « Un cours », le texte extrait de ton cours (jamais le fichier) et le plan de ce cours sont gardés avec ton compte, pour que tu le retrouves et voies ses autres notions. Ils sont effacés 30 jours après la dernière fois que tu utilises ce cours, et aussi quand tu effaces ton compte. Tes tableaux sont gardés sur ton compte jusqu'à ce que tu les effaces (60 au plus)."),
    ),
    section("fin", "7. Effacer ton compte",
      p("a", "Tu peux exporter tes données et effacer ton compte à tout moment (page Compte, bouton « Compte » de l'accueil). L'effacement est immédiat et résilie un abonnement en cours (sans remboursement de la période commencée, voir les CGV)."),
    ),
    section("dispo", "8. Disponibilité, changements",
      p("a", "Griboard est en bêta : il peut être interrompu pour maintenance ou s'arrêter un jour ; tu en seras prévenu par e-mail si tu as une offre payante en cours. Ces CGU peuvent changer : la nouvelle version s'applique à partir de son acceptation (elle est datée en haut de la page)."),
    ),
    section("droit", "9. Droit applicable",
      p("a", "Ces CGU sont soumises au droit français. En cas de litige, écris-nous d'abord ; la médiation de la consommation est décrite dans les CGV."),
    ),
  ];
}

function cgv(f: Facts, grid: Grid): ReactNode[] {
  // B0h: the prices and minutes of the grid of the API (`GET /offres`, one source)
  // T1: three offers, each in three periods, and the Pass révision
  const pass = grid.offres.find((o) => o.id === "pass");
  const list = OFFRES.map((offre) => {
    const periods = PERIODES.map((p) => grid.offres.find((o) => o.id === `${offre}_${p.id}`)).filter((o) => !!o);
    const name = periods[0]?.nom ?? offre;
    const prices = periods.map((o) => `${euros(o.cents)} par mois en ${o.periode} (${billingOf(o).replace("Facturé", "facturé")})`).join(" ; ");
    return { name, price: `${periods[0]?.minutes ?? 0} minutes par mois`, detail: prices };
  });
  if (pass) list.push({ name: pass.nom, price: euros(pass.cents), detail: `${pass.minutes} minutes pendant ${pass.jours} jours, payé une fois` });
  const subs = OFFRES.map((offre) => grid.offres.find((o) => o.id === `${offre}_mensuel`)).filter((o) => !!o);
  const minutesLine = `${subs.map((o) => o.nom).join(", ").replace(/, ([^,]*)$/, " et $1")} donnent ${subs.map((o) => o.minutes).join(", ").replace(/, ([^,]*)$/, " et $1")} minutes par mois, quelle que soit la période de facturation (mensuelle, trimestrielle ou annuelle)`;
  return [
    section("vendeur", "1. Le vendeur",
      p("a", <>{publisher(f)}, SIREN {f.siren}, {fact(f.adresse, "adresse")}. Contact : {mail(f)}.</>),
    ),
    section("offres", "2. Les offres, en minutes",
      <ul key="l">{list.map((o) => <li key={o.name}><b>{o.name}</b> : {o.price} ; {o.detail}</li>)}</ul>,
      p("a", `Prix en euros, toutes taxes comprises. ${VAT_LINE}.`),
      p("b", `Les minutes sont des minutes de leçon ramenées à la vitesse normale. ${minutesLine}, le Pass révision ${pass?.minutes ?? 0} minutes pendant ${pass?.jours ?? 0} jours. Les minutes d'une période ne sont pas reportées sur la suivante. Une leçon commencée va toujours jusqu'au bout. Une étape affichée compte au moins sa durée normale, même passée ou sautée ; une leçon laissée ouverte sans action compte au plus 2 minutes de plus sur une étape. Pour protéger le service, un plafond de dépense par jour peut faire attendre le lendemain avant une nouvelle leçon, abonné ou non.`),
    ),
    section("commande", "3. Commande et paiement",
      p("a", "Tu choisis une offre dans « Passer à Major », tu coches la case des CGV, puis tu paies par carte sur la page de paiement de Stripe. Si tu as moins de 18 ans, demande l'accord de tes parents avant d'acheter. Les abonnements (Essentiel, Plus et Intensif, facturés chaque mois, tous les 3 mois ou chaque année) sont payés d'avance et renouvelés automatiquement à la fin de chaque période ; le Pass révision est payé une fois, sans renouvellement."),
    ),
    section("resiliation", "4. Résiliation",
      p("a", "Tu résilies à tout moment, sans frais, dans la page Compte → « Gérer mon abonnement ». La résiliation prend effet à la fin de la période déjà payée : tu gardes tes minutes jusque-là, puis tu reviens à l'offre gratuite. Rien n'est remboursé pour une période commencée, sauf erreur de notre part. Si un remboursement est fait (même partiel), l'offre et l'abonnement s'arrêtent tout de suite. Au renouvellement, l'offre reste active 24 heures après la fin de la période le temps que le paiement passe ; un paiement refusé ramène à l'offre gratuite."),
    ),
    section("retractation", "5. Droit de rétractation",
      p("a", "Tu as 14 jours après l'achat pour te rétracter, sans donner de raison, en écrivant à l'adresse de contact."),
      p("b", "Le service commence tout de suite : en cochant la case avant de payer, tu demandes qu'il commence avant la fin de ce délai. Si tu te rétractes ensuite, tu paies seulement la part déjà utilisée (les minutes de leçon consommées). Une fois le service entièrement fourni (par exemple toutes les minutes du Pass utilisées), tu ne peux plus te rétracter (article L221-28 du Code de la consommation)."),
    ),
    section("garantie", "6. Si quelque chose ne va pas",
      p("a", <>Les leçons sont générées par une intelligence artificielle et peuvent contenir des erreurs (voir les CGU). Un problème de paiement ou de minutes : « Signaler un problème » (catégorie Paiement) ou {mail(f)}. Nous répondons sous 7 jours.</>),
    ),
    section("mediation", "7. Médiation de la consommation",
      p("a", <>Si un litige n&apos;est pas réglé après ta réclamation écrite, tu peux saisir gratuitement le médiateur de la consommation : {fact(f.mediateur_nom, "nom du médiateur")}, {fact(f.mediateur_coordonnees, "coordonnées du médiateur")}.</>),
      p("b", "Ces CGV sont soumises au droit français."),
    ),
  ];
}

function privacy(f: Facts): ReactNode[] {
  return [
    section("responsable", "1. Qui est responsable",
      p("a", <>{publisher(f)}, SIREN {f.siren}. Pour toute question sur tes données : {mail(f)}.</>),
    ),
    section("donnees", "2. Les données, et pourquoi",
      <ul key="l">
        <li><b>Ton compte</b> : e-mail, prénom (proposé par Google s&apos;il le donne, modifiable ; le tuteur le dit en début de leçon), déclaration d&apos;avoir 15 ans ou plus, dates de création et de connexion, acceptation des CGU et des CGV (version et date). Pour te connecter et te réserver le service (15 ans et plus) ; base : le contrat.</li>
        <li><b>Tes leçons</b> : ta demande, les documents déposés, tes questions (écrites, ou dites au micro puis transcrites), tes tableaux, le temps de leçon. Pour faire la leçon et compter tes minutes ; base : le contrat.</li>
        <li><b>Le paiement</b> : ton offre, ses dates, ton identifiant client chez Stripe. Ta carte reste chez Stripe. Base : le contrat et nos obligations comptables.</li>
        <li><b>Tes signalements</b> : la catégorie, ton texte, la leçon, son tableau et son étape. Pour corriger les erreurs.</li>
        <li id={REMINDERS_ANCHOR} data-testid="legal-reminders"><b>Les rappels par e-mail</b> : avec un compte, Gribou peut t&apos;écrire deux sortes de rappels : « Tes minutes sont revenues » (le lundi, si tu n&apos;es pas venu depuis une semaine, et jamais si ton offre payante a encore des minutes) et « Reprends où tu t&apos;étais arrêté » (3 jours après une leçon laissée en plein milieu, une seule fois par leçon). <b>Au plus un rappel tous les 3 jours, et deux par semaine.</b> Pour les arrêter : le lien « Me désinscrire en un clic » en bas de chaque rappel (sans te connecter), ou l&apos;interrupteur « Recevoir des rappels » de la page Mon compte. Les e-mails de service (connexion, paiement, résiliation, compte inactif, bienvenue) ne sont pas des rappels : ils arrivent toujours. Base : notre intérêt légitime à t&apos;aider à continuer.</li>
        <li><b>Sécurité</b> : l&apos;adresse IP et les cookies de connexion, pour limiter les abus (gardés en mémoire une heure). Base : notre intérêt légitime.</li>
      </ul>,
      p("a", "Nous ne vendons pas tes données, ne faisons pas de publicité et n'utilisons pas tes données pour entraîner des modèles."),
      <div key="micro" id={MIC_ANCHOR} data-testid="legal-micro">
        <h3>Ta voix, quand tu parles au micro</h3>
        <ul>
          <li>
            <b>Par ton navigateur</b> (le plus souvent) : Griboard utilise la reconnaissance vocale intégrée à ton navigateur. Ta voix est alors envoyée <b>par le navigateur</b> au service de son éditeur, qui la transforme en texte selon sa propre politique de confidentialité : <b>Google</b> pour Chrome, <b>Microsoft</b> pour Edge, <b>Apple</b> pour Safari sur Mac. Griboard ne reçoit que le texte, jamais ta voix.
          </li>
          <li>
            <b>Par Griboard</b> (quand le navigateur ne la propose pas ou qu&apos;elle échoue, par exemple Firefox, Brave, et tous les navigateurs sur iPhone et iPad) : l&apos;enregistrement de ce que tu dis est envoyé à notre serveur, qui le fait transcrire par Mistral AI (France), puis ne garde que le texte.
          </li>
        </ul>
        <p>Tu peux couper le micro à tout moment (🎙️) et écrire tes questions à la place.</p>
      </div>,
    ),
    section("age", "3. 15 ans et plus",
      p("a", "Griboard est réservé aux personnes de 15 ans et plus : à partir de 15 ans, tu peux accepter seul le traitement de tes données pour ce service (article 45 de la loi Informatique et Libertés)."),
    ),
    section("sous-traitants", "4. Qui d'autre les traite",
      <table key="t" className="legal-table" data-testid="legal-processors">
        <thead><tr><th>Prestataire</th><th>Pays</th><th>Pour quoi faire</th></tr></thead>
        <tbody>{PROCESSORS.map((x) => <tr key={x.name}><td>{x.name}</td><td>{x.country}</td><td>{x.purpose}</td></tr>)}</tbody>
      </table>,
      p("a", <>Le serveur est hébergé par OVH à {f.hebergement}. Les envois hors de l&apos;Union européenne (États-Unis, Royaume-Uni) sont encadrés par une décision d&apos;adéquation de la Commission européenne (dont le Data Privacy Framework) ou par ses clauses contractuelles types.</>),
    ),
    section("durees", "5. Combien de temps",
      <ul key="l">
        <li>Compte, tableaux, signalements : jusqu&apos;à ce que tu effaces ton compte (l&apos;effacement est immédiat), ou <b>3 ans après ta dernière visite</b> : un compte sans connexion ni visite pendant 3 ans est effacé automatiquement, après un e-mail envoyé un mois avant (te connecter avant la date suffit à le garder). Un abonnement en cours n&apos;est jamais effacé.</li>
        <li>Sauvegardes de la base (pour réparer une panne) : copies chiffrées, gardées au plus 35 jours ; une donnée effacée en disparaît au plus tard au bout de ce délai.</li>
        <li>Documents déposés : en mémoire du serveur, une heure après la dernière activité. Leçon en cours (son tableau, tes réponses) : 24 heures après la dernière activité ; avec un compte et les rappels activés, 5 jours, pour que tu puisses la reprendre où tu t&apos;étais arrêté. « Un cours » (le texte extrait, jamais le fichier, et son plan) : sur ton compte, effacé 30 jours après ta dernière utilisation de ce cours, et avec ton compte.</li>
        <li>Liens de connexion : 15 minutes, puis effacés un jour après.</li>
        <li>Offre d&apos;essai : une empreinte (non réversible) de ton e-mail et de ton appareil est gardée après l&apos;effacement du compte, pour qu&apos;il n&apos;y ait qu&apos;un essai.</li>
        <li>Temps et coût des leçons : gardés sans lien avec ton compte après son effacement (statistiques).</li>
        <li>Factures et paiements : chez Stripe, 10 ans (obligation comptable), même après l&apos;effacement du compte.</li>
      </ul>,
    ),
    section("droits", "6. Tes droits",
      p("a", "Tu peux accéder à tes données, les corriger, les exporter (page Compte → « Exporter mes données », un fichier JSON), les effacer (« Effacer mon compte »), t'opposer à un traitement ou le limiter."),
      p("b", <>Pour tout le reste : {mail(f)}. Si tu n&apos;es pas satisfait de notre réponse, tu peux saisir la CNIL (cnil.fr).</>),
    ),
    section("cookies", "7. Cookies : seulement ceux qui sont nécessaires",
      p("a", "Griboard n'utilise que des cookies nécessaires au service : pas de mesure d'audience, pas de publicité, pas de réseau social. C'est pourquoi aucun bandeau ne te demande ton accord."),
      <table key="t" className="legal-table" data-testid="legal-cookies">
        <thead><tr><th>Cookie</th><th>À quoi il sert</th><th>Durée</th></tr></thead>
        <tbody>{COOKIES.map((c) => <tr key={c.name}><td><code>{c.name}</code></td><td>{c.purpose}</td><td>{c.life}</td></tr>)}</tbody>
      </table>,
      p("b", "Le navigateur garde aussi, sur ton appareil, tes réglages, une copie de tes tableaux et de la leçon en cours (stockage local), pour que la leçon continue si la connexion coupe. La page de paiement de Stripe pose ses propres cookies, nécessaires au paiement."),
    ),
  ];
}

export const LEGAL_TITLES: Record<LegalDoc, string> = {
  "mentions-legales": "Mentions légales",
  cgu: "Conditions générales d'utilisation (CGU)",
  cgv: "Conditions générales de vente (CGV)",
  confidentialite: "Politique de confidentialité",
};

export function legalBody(doc: LegalDoc, facts: Facts, grid: Grid = DEFAULT_GRID): ReactNode[] {
  switch (doc) {
    case "mentions-legales":
      return mentions(facts);
    case "cgu":
      return cgu(facts, grid);
    case "cgv":
      return cgv(facts, grid);
    case "confidentialite":
      return privacy(facts);
  }
}
