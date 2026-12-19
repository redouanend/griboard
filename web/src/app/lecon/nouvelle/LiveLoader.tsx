"use client";
// Lesson « au fil » (S08k2): /lecon/nouvelle?enonce=…&mode=…&niveau=…&arrets=…&deroule=…
// asks the API for the header and step 1 (POST /generation/fil, server-sent events), then for
// each next step when a step starts playing (POST …/suite, one step ahead), again after the
// student's answer (the step may come back rewritten), and for a mini-step when the student
// asks a question (POST …/question). Every change is prepared (/scenario/preparer?partiel=1,
// with the solutions not shown: no hole in the notebook); the lesson waits on
// « Visualisation… » when the next step is not there yet. ?vitesse= (tests).
// S08j: without a statement, a small form starts the lesson; a step that could not be written
// offers « Réessayer la suite » or « Terminer la leçon ».
// S11c: with the « Voix » setting on, the voice of each step is fetched as soon as the step
// comes (GET …/voix/{step}, the API says it in background); a step whose voice is not there
// yet waits on the same « Visualisation… » as a step not written yet. The setting is sent at
// the start and with each /suite (off: the API says nothing more).
// S11d: the tutor of the settings is sent at the start (`tuteur`). While step 1 is written, the
// tutor says « Voyons ça… » and the statement (shown on a sticky note), then the plan once the
// header came (GET …/voix/_debut, …/voix/_plan); step 1 follows by itself after it. Another
// tutor in the settings: POST …/tuteur, the steps not begun are asked their voice again. The
// short phrases (relances) are said at the moments of the player, in the tutor's voice.
// S11g: a cut start stream is followed again (GET …/flux?depuis=N), never asked again; the
// session goes in the URL (?session=): a page loaded again takes up the lesson written so far
// (GET /generation/fil/{id}), its voices from the cache and the position kept by the player.
// The spoken start begins with « Bonjour {prénom} ! » (setting « Ton prénom »).
// S11g2: no waiting screen: the board opens as soon as the session is there, with two steps
// added by the player (lib/lesson/opening.ts): `accueil` (« Bonjour … ! », voice `_debut`),
// then, once the header came, `programme` (« Aujourd'hui, on voit … » and the title, « Au
// programme … » and the plan in the margin, voice `_plan`); step 1 explains the statement.
import { fetchHello } from "@/lib/lesson/hello";
import type { Presented } from "@/lib/lesson/presented";
import { askedQuestion, readDecision, waitsAfter } from "@/lib/lesson/chat";
import { readErase } from "@/lib/lesson/wiped";
import { readActs } from "@/lib/lesson/actions";
import { missingOnBoard, readJump, revisionOf, Turns } from "@/lib/lesson/versions";
import { DATABASE_DOWN, EMPTY, lateCheck, refusalOf, RESTING, TOO_MANY, type Refusal } from "@/lib/temps/temps";
import { MajorDialog } from "@/components/offers/MajorDialog";
import { AccountDialog } from "@/components/compte/AccountDialog";
import { EndScreen } from "@/components/fin/EndScreen";
import { CONTINUE_ASK } from "@/lib/fin/fin";
import dynamic from "next/dynamic";
import { useRouter, useSearchParams } from "next/navigation";
import { Fragment, useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";

import { readJson, unreachableText } from "@/lib/api";
import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import {
  FIL_START, filAnswer, filDone, filReducer, filTemps, playable, readCut, splitVoice, type FilAction, type FilEvent, type FilMode, type Split,
} from "@/lib/lesson/fil";
import {
  clockText, failureText, FILE_ACCEPT, followStart, isVideo, linkInfo, linkKind, linkLabel, sendLink, sendText, videoCountText, START_FAILED, startErrorText, exerciseUrl, liveQuery, liveRequest, liveSession, loadKept, saveKept, uploadFile,
  documentChoice, missingFigure, nextExercise, notionUrl, otherNotions, uploadFigure, type FoundExercise, type LessonSource, type LinkInfo, type LiveRequest, type MissingFigure,
} from "@/lib/lesson/live";
import { askedAtVerdict, type EarlyCall, type Judged } from "@/lib/lesson/answer-flow";
import { LIVE_STALL_MS, START_WATCH, stallHeld, watchStart, type StartWatch } from "@/lib/lesson/startWatch";
import { floor } from "@/lib/lesson/floor";
import { waitTurn, type GribouAsked, type GribouTurn } from "@/lib/lesson/gribou-turn";
import { askQuestion, GribouPicker, markDelay, gribouUrl, readGribou, readSaid, Speaker, wordsOf, type GribouLine, type Said } from "@/lib/lesson/gribou";
import type { Reaction } from "@/lib/lesson/answer-flow";
import { HAND_FAULT, type BlockAction, type HandLive, type HandReply, type OrderAnswer } from "@/lib/lesson/LessonScreen";
import { finAnswer, readFait, readMs, SpeechTurn, type SaidLine } from "@/lib/lesson/parole";
import { interventionUrl, pathOf, readTool, type InterventionPath } from "@/lib/lesson/agent";
import type { BoardItem } from "@/lib/lesson/pointing";
import { EarlyAnswer, lostAnswer, lostCause, Tape } from "@/lib/lesson/early";
import { actionReaction } from "@/lib/lesson/blocks";
import { filModeOf } from "@/lib/lesson/modes";
import { quickOf } from "@/lib/lesson/quick";
import { ACCUEIL, OPENING, PROGRAMME, isQuietProgramme, openingCount, openingScenario, quietProgramme, type OpeningTexts } from "@/lib/lesson/opening";
import { GribouStart } from "@/lib/lesson/GribouStart";
import { readProgress, startNotches, startScreen } from "@/lib/lesson/gribou-start";
import { cleanName, loadSettings, NAME_MAX, preparerUrl, saveSettings } from "@/lib/lesson/settings";
import { TutorCards } from "@/lib/lesson/TutorCards";
import { TutorChoice } from "@/lib/lesson/TutorChoice";
import { BoardWait, WAIT_TEXT } from "@/lib/lesson/BoardWait";
import { waitFor, wantsCard } from "@/lib/lesson/tutor-choice";
import { prewarm } from "@/lib/board/math";
import { askAgainNearEnd, askNextAtStart, awaitedNow } from "@/lib/lesson/ahead";
import { checkName, NAME_REFUSED } from "@/lib/lesson/names";
import { spoken } from "@/lib/lesson/spoken";
import { cachedOnly, GRIBOU_FALLBACK, isReaction, REACT_WAIT_MS, readingMs, TUTOR_FALLBACK } from "@/lib/lesson/reaction";
import { phraseUrl, playPhrase, RelancePicker, type Situation, type Tutor } from "@/lib/lesson/tutors";
import { lateVoice, orLate, readRhythm, readStepVoice, stepSig, STEP_VOICE_WAIT_MS, voicedSteps, PAUSES, STEP_PAUSE, VOICE_PAUSE, type Pauses, type StepVoice } from "@/lib/lesson/voice";
import { fetchAgain, passingStatus, sendSoft, twice } from "@/lib/lesson/retry";
import { prepErrorText, reportRetry, type StopReason } from "@/lib/lesson/stop";
import type { Scenario } from "@/lib/scenario/types";
import { boardStore } from "@/lib/compte/boards";
import { currentMe } from "@/lib/compte/account";
import { lateTerms, lessonAgainUrl, withTerms } from "@/lib/compte/terms";
import { BOARD_GONE, boardOf, type BoardState } from "@/lib/tableaux/store";
import { goneChoices } from "@/lib/lesson/gone";
import { keepLesson, loadLesson, type KeptLesson } from "@/lib/lesson/revisit";
import { withoutSteps } from "@/lib/lesson/retour";
import { useTabTitle } from "@/lib/seo/useTabTitle";
import { boardUrl, examBody, examHref, examLessonOf, MOCK, notionsOf, type ExamLesson } from "@/lib/examen/exam";
import { loadExam, markNotion } from "@/lib/examen/keep";
import { keepVisite, loadTexts, mayPropose, phraseUrl as visiteUrl, PROPOSAL, startVisite } from "@/lib/visite/visite-steps";

import { LAST_TRACED, oralTimes, postOralTrace } from "@/lib/lesson/oral";
import { resumeOfDecision } from "@/lib/lesson/resume-ask";
import { ACK_SITUATIONS, AckGate, ackDelay, ackKind, ackSituation } from "@/lib/lesson/accuse";
import { PREPARE, prepareDelays, WaitPhrases } from "@/lib/lesson/transition";
import { useStreamMicro } from "@/lib/micro/flux";
import { recordingFile } from "@/lib/micro/audio";
import { Reread } from "./Reread";

import "@/lib/board/fonts.css";

// R42: formulas converted while the plan is written: the TeX parser, the fonts and the glyphs
// most formulas use (fraction, root, powers) ready before the first one is drawn
const WARM_TEX = [{ tex: "\\frac{dh}{dt} = \\sqrt{x^2 + 1} \\times \\pi", display: false }];
// S11g: the lesson is gone (a page loaded again more than an hour later, a restarted API)
const EXPIRED = BOARD_GONE;
const REFUSED = "Je ne peux pas faire cette leçon. Reformule ta demande : rien n'a été décompté.";
const CUT = "La connexion avec le tuteur est coupée. Recharge la page : la leçon reprendra où elle en était.";

/** S11g: the session in the URL, so that a page loaded again takes up this lesson. */
/** SN1: a pause of the API, or the default when it is not a sane number (0 to 3 s). */
const num = (v: unknown, fallback: number): number => (typeof v === "number" && v >= 0 && v <= 3 ? v : fallback);

function keepInUrl(id: string): void {
  if (!id) return;
  const url = new URL(window.location.href);
  if (url.searchParams.get("session") === id) return;
  url.searchParams.set("session", id);
  window.history.replaceState(window.history.state, "", url.toString());
}

/** S14e: « Mes tableaux »: the lesson whose plan just arrived (or taken up again) is kept (B0a:
 * on the server once signed in, and in the browser): title, mode, subject guessed, date, session, state. Never stops a lesson. */
function keepBoard(id: string, header: unknown): void {
  try {
    // E1: a board of a page « Mon examen » is kept in its page (in progress, its lesson), not
    // as a board of its own
    const exam = examLessonOf(new URLSearchParams(window.location.search));
    if (exam) {
      if (id) void markNotion(exam.id, exam.rank, "e", id);
      return;
    }
    const board = boardOf(id, header as Record<string, unknown> | null, new URLSearchParams(window.location.search));
    if (board) void boardStore().then((store) => store.save(board));
  } catch {
    // storage refused: the lesson is not listed
  }
}

function keepBoardState(id: string, state: BoardState): void {
  if (!id || examLessonOf(new URLSearchParams(window.location.search))) return; // E1: not a board
  try {
    void boardStore().then((store) => store.setState(id, state));
  } catch {
    // storage refused
  }
}

// R14: a layout missed (5xx, network, after its two new tries) is asked again this much later,
// PREP_ROUNDS times in a row at most, before the card « Gribou n'a pas pu finir ce tableau »
const PREP_ROUNDS = 2;
const PREP_AGAIN_MS = 1500;
const RELANCE_WAIT_MS = 3000; // S11e: longest wait for a relance (the lesson waits for it)
const ORDER_WAIT_MS = 4000; // R19: longest wait for the API told of a direct order (a move in the plan)
const GRIBOU_QUESTION_WAIT_MS = 20000; // S13h: the question, made when its step arrives (Gemini ≈ 5 s)

const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario; rev: number };

async function post(url: string, body: object): Promise<Record<string, unknown>> {
  const res = await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  const out = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) return { type: "error", reason: String(out.detail ?? `erreur ${res.status}`), status: res.status };
  return out;
}

/** S13m: a POST answered line by line (one JSON object each): `onLine` for each one, the last
 * one returned (the answer); an error or nothing: {type: "error"}. */
// F1: every step and every mini-step read line by line (its beats played as they come)
const STREAM_STEPS = true;

async function postLines(url: string, body: object | null, onLine: (line: Record<string, unknown>) => void, signal?: AbortSignal): Promise<Record<string, unknown>> {
  try {
    // F1: `body` null: a GET read line by line the same way
    const res = await fetch(url, body === null ? { signal } : { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal });
    if (!res.ok || !res.body) return { type: "error", reason: `erreur ${res.status}`, status: res.status };
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    let last: Record<string, unknown> = { type: "error", reason: "vide" };
    const take = (text: string) => {
      if (!text.trim()) return;
      try {
        last = JSON.parse(text) as Record<string, unknown>;
      } catch {
        return;
      }
      onLine(last);
    };
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      let nl = buffer.indexOf("\n");
      while (nl >= 0) {
        take(buffer.slice(0, nl));
        buffer = buffer.slice(nl + 1);
        nl = buffer.indexOf("\n");
      }
    }
    take(buffer);
    return last;
  } catch (e) {
    return { type: "error", reason: (e as Error).message };
  }
}

/** B0g: the first name kept on the account (never waits more than 1 s: the lesson starts). */
async function accountName(): Promise<string> {
  const late = new Promise<null>((r) => setTimeout(() => r(null), 1000));
  const me = await Promise.race([currentMe(), late]);
  return checkName(me?.eleve?.nom ?? "").name;
}

/** S13m: the developer mode (?dev=1) kept from the form to the lesson (the start measured). */
const devTail = () => (new URLSearchParams(window.location.search).get("dev") === "1" ? "&dev=1" : "");

/** S13m: the title of the annex page of an action on a block (as MINI_TITLES, fil.py). */
// A1: our wordings (identite-et-limites), the same as the menu and the API's zone titles
const BLOCK_TITLES: Record<BlockAction, string> = { expliquer: "Explique-moi ça", simple: "Encore plus simple", exemple: "Montre un exemple" };

export function LiveLoader() {
  const [fil, dispatch] = useReducer(filReducer, FIL_START);
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const preparedRef = useRef<Ready | null>(null);
  useEffect(() => {
    preparedRef.current = prepared;
  }, [prepared]);
  const [quietPlan, setQuietPlan] = useState<boolean | null>(null); // V1: fixed once the programme began
  const [reread, setReread] = useState<KeptLesson | null>(null); // SN4: expired, read again from the browser
  const [error, setError] = useState("");
  const params = useSearchParams();
  const req = useMemo(() => liveRequest(new URLSearchParams(params.toString())), [params]);
  // S11g: the lesson to take up (a page loaded again), read once: the URL gets it later
  const [resumed] = useState(() => liveSession(new URLSearchParams(params.toString())));
  const v = Number(params.get("vitesse"));
  const speed = Number.isFinite(v) && v > 0 ? v : undefined;
  const [finished, setFinished] = useState(false); // « Terminer la leçon » after a stop
  const [prepTry, setPrepTry] = useState(0); // S13n: « Réessayer » prepares the same steps again
  const [prepFailed, setPrepFailed] = useState(""); // S08l: a later preparation failed (S13n: its error)
  const prepRounds = useRef(0); // R14: preparations missed in a row (5xx, network), each tried 3 times
  // S08n: the student's board font, the notebook's lines are cut with it (read in the browser)
  const [font, setFont] = useState<string | null>(null);
  useEffect(() => {
    Promise.resolve(loadSettings(window.localStorage)).then((s) => {
      setFont(s.font);
      // R42: MathJax and its fonts made ready while the plan is written (idle time), never in
      // the first frame of the board
      prewarm(WARM_TEX, s.font);
    });
  }, []);
  const wait = Number(params.get("attente")); // tests: the stall delay (ms)
  const stallMs = Number.isFinite(wait) && wait > 0 ? wait : undefined;
  // R8 (point 55): where the start stands for the browser's delay (reading, generation, end)
  const [watch, setWatch] = useState<StartWatch>(START_WATCH);
  const started = useRef(false); // one request, even when React runs the effect twice (dev)
  // preparations are numbered: an older answer that comes after a newer one is dropped
  const asked = useRef(0);
  const applied = useRef(0);
  // what the calls need now (callbacks of the player keep their first closure)
  const now = useRef(fil);
  useEffect(() => {
    now.current = fil;
  }, [fil]);
  useStreamMicro(fil.id); // STT1: the recognition in a stream (when the API has one), the voice woken
  const events = useRef<FilEvent[]>([]);
  const playing = useRef(""); // the step being played (the API writes the one after it)
  const begun = useRef(new Set<string>());
  // R47: steps whose next step was asked ahead and has not come; steps in their last seconds
  const aheadPending = useRef(new Set<string>());
  const nearEnd = useRef(new Set<string>());
  const calls = useRef(0);
  const latest = useRef(new Map<string, number>());
  const atVerdict = useRef<EarlyCall | null>(null); // R46: the call made at a final verdict
  // C3: the student's turns (an answer to an older turn is ignored), what the student erased
  // (each change a new board revision) and the steps already thrown away for it
  const turns = useRef(new Turns());
  const [wiped, setWiped] = useState<readonly string[]>([]);
  const rejected = useRef(new Set<string>());
  const shown = useRef(new Set<string>()); // the steps that started playing once
  // S11c: the voice of the steps (by id), the texts each was asked for, the setting
  const [voices, setVoices] = useState<ReadonlyMap<string, StepVoice | "none">>(new Map());
  // S13m: an annex page opened at once (its title), while its content is written
  const [annexWait, setAnnexWaitState] = useState<{ title: string; n: number } | null>(null);
  const annexWaitNow = useRef(false);
  const setAnnexWait = (title: string | null) => {
    annexWaitNow.current = !!title;
    setAnnexWaitState((w) => (title ? { title, n: (w?.n ?? 0) + 1 } : null));
  };
  const [voicePause, setVoicePause] = useState(VOICE_PAUSE);
  const [voiceStepPause, setVoiceStepPause] = useState(STEP_PAUSE);
  const [voicePauses, setVoicePauses] = useState<Pauses>(PAUSES); // SN1
  const [voiceOn, setVoiceOn] = useState(true);
  const voiceRef = useRef(true);
  const askedVoice = useRef(new Map<string, string>());
  // C4: when POST /generation/fil was sent (the browser's first words are told to the API from it)
  const postedAt = useRef<number | null>(null);
  const seenSent = useRef(new Set<string>());
  // S13c: step -> the text of its part after a cut, whose voice is the old voice split (the
  // board may still show the whole step for a render: it is not asked again meanwhile)
  const cutVoice = useRef(new Map<string, string>());
  const voicesNow = useRef(voices);
  useEffect(() => {
    voicesNow.current = voices;
  }, [voices]);
  // S11d: the tutor, the spoken start, the relances
  const tutorRef = useRef("");
  // R36 (R35 point 8): the greeting of the loading screen: true once said (the opening's
  // « Bonjour … ! » is then only written: one « Bonjour » per lesson)
  const greeted = useRef<Promise<boolean>>(Promise.resolve(false));
  const helloSay = useRef<(url: string, text: string) => Promise<void>>(async () => undefined);
  const paroleMode = useRef(false); // V3: the API's interventions go through …/intervention/parole
  const interventionPath = useRef<InterventionPath>("decision"); // AG1: « agent »: POST …/agent
  const [tutor, setTutor] = useState<Tutor | null>(null);
  const [voiceGen, setVoiceGen] = useState(0); // another tutor: the voices are asked again
  // S14d: the card « Avec qui tu veux travailler ? » holds the start while the lesson is
  // written (asked by the home page; never on a lesson taken up again)
  const [cardOpen, setCardOpen] = useState(() => !!req && !resumed && wantsCard(new URLSearchParams(params.toString())));
  const cardAtStart = useRef(cardOpen); // R36: the tutor is chosen first: no greeting before
  const [cardSetting] = useState(() => (typeof window === "undefined" ? "" : loadSettings(window.localStorage).tutor));
  const [tutorPick, setTutorPick] = useState(""); // the tutor chosen on the card (the settings follow)
  // S11g2: the texts of the opening steps (from the API: the same as the ones said)
  const [guard, setGuard] = useState<Refusal | null>(null); // B0b: a start refused by the guards
  const [guardDialog, setGuardDialog] = useState(true);
  const [refused, setRefused] = useState(""); // S13ze: the polite message of a request refused (S13k)
  const [opening, setOpening] = useState<OpeningTexts>({ hello: "", start: [] });
  const audio = useRef<HTMLAudioElement | null>(null);
  const picker = useRef(new RelancePicker());
  // S12b: Gribou (its phrases, its own audio element: one Gribou phrase at a time)
  const gribouPick = useRef<GribouPicker | null>(null);
  const gribouSpeaker = useRef<Speaker | null>(null);
  useEffect(() => {
    void fetch("/api/voix/gribou")
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => {
        const info = readGribou(j);
        if (info) gribouPick.current = new GribouPicker(info);
      })
      .catch(() => undefined);
  }, []);
  // S09: the document read (title, thumbnail) and, when it holds several exercises, the choice
  const [source, setSource] = useState<LessonSource | null>(null);
  const [choice, setChoice] = useState<FoundExercise[] | null>(null);
  const [missing, setMissing] = useState<MissingFigure | null>(null); // S13k2: a figure the statement refers to
  // G2: the start screen: the pages being read (event `progression`), the programme started
  const [readPages, setReadPages] = useState<number[]>([]);
  const [programmeOn, setProgrammeOn] = useState(false);
  const startedAt = useRef(0); // C1: when this lesson came on screen (the end card says « N min »)
  const [endMinutes, setEndMinutes] = useState(0);
  const [ended, setEnded] = useState(false); // S13k: the lesson was played to its end
  const [nextShut, setNextShut] = useState(false); // S14f: the end closed (« × », Escape, A3: a big button)
  const [endBand, setEndBand] = useState(0); // A3: the height of the end band: the board zooms out above it
  const [replay, setReplay] = useState(0); // A3: « Revoir le tableau » (played again from the start)
  // SG2: at the end of the first board, Gribou offers its guided tour (once per student)
  const [offer, setOffer] = useState("");
  const offerVoice = useRef<Speaker | null>(null);
  useEffect(() => {
    if (!ended) return;
    let gone = false;
    void loadTexts().then((texts) => {
      if (gone || !texts || !mayPropose(window.localStorage, texts)) return;
      keepVisite(window.localStorage, { proposee: true });
      setOffer(texts[PROPOSAL]);
      if (!loadSettings(window.localStorage).voice) return;
      void fetch(visiteUrl(PROPOSAL))
        .then((r) => (r.ok ? r.json() : null))
        .then((j: { url?: string | null } | null) => {
          if (gone || !j?.url) return;
          offerVoice.current ??= new Speaker(new Audio());
          void offerVoice.current.play(j.url);
        })
        .catch(() => undefined);
    });
    return () => {
      gone = true;
    };
  }, [ended]);
  useEffect(() => () => offerVoice.current?.stop(), []);
  const onSource = (ev: Record<string, unknown> | null | undefined) => {
    if (!ev || typeof ev.title !== "string") return;
    const str = (v: unknown) => (typeof v === "string" ? v : "");
    setSource({
      title: ev.title, thumbnail: str(ev.thumbnail), doubt: !!ev.doubt,
      kind: str(ev.kind), name: str(ev.name), url: str(ev.url), minutes: typeof ev.minutes === "number" ? ev.minutes : 0, // S10
      exercises: typeof ev.exercices === "number" ? ev.exercices : 0, next: nextExercise(ev), note: str(ev.note), // S13k
      pages: strings(ev.pages), notions: strings(ev.notions), // D1
    });
    setOpening((o) => ({ ...o, title: ev.title as string }));
  };

  useEffect(() => {
    if (!req || started.current) return;
    started.current = true;
    const settings = loadSettings(window.localStorage);
    voiceRef.current = settings.voice;
    tutorRef.current = settings.tutor;
    setVoiceOn(voiceRef.current);
    const onSession = (ev: Record<string, unknown>) => {
      interventionPath.current = pathOf(ev.intervention); // AG1: TUTEUR_AGENT, decided at the start
      // V3: told by the API (INTERVENTION_MODE); AG1: the agent's stream is read the same way
      paroleMode.current = interventionPath.current !== "decision";
      const voice = ev.voice as { pause?: unknown; step_pause?: unknown; pauses?: Partial<Record<keyof Pauses, unknown>> } | undefined;
      if (typeof voice?.pause === "number") setVoicePause(voice.pause);
      if (typeof voice?.step_pause === "number") setVoiceStepPause(voice.step_pause);
      const ps = voice?.pauses; // SN1: an invalid value keeps the default
      if (ps) setVoicePauses((old) => ({ linked: num(ps.linked, old.linked), definition: num(ps.definition, old.definition), before: num(ps.before, old.before) }));
      const got = ev.tutor as Tutor | undefined;
      if (got?.id) {
        tutorRef.current = got.id;
        setTutor(got);
        const rhythm = readRhythm((got as { rhythm?: unknown }).rhythm); // SN3: the tutor's pace
        setVoicePauses((old) => ({ ...old, rhythm }));
      }
    };
    (async () => {
      try {
        let since = 0;
        let session = resumed; // S14e: the id the board is kept under
        if (resumed) {
          // S11g: a page loaded again: the lesson written so far, nothing written again
          const [res] = await Promise.all([fetch(`/api/generation/fil/${resumed}`), loadFonts().then(clearWidths)]);
          if (res.status === 404) {
            // SN4: the copy kept in this browser is read again (nothing generated again)
            const copy = loadLesson(window.localStorage, resumed);
            keepBoardState(resumed, copy ? "a_relire" : "expiree"); // S14e: « Mes tableaux »
            if (copy) return setReread(copy);
            throw new Error(EXPIRED);
          }
          if (!res.ok) throw new Error(`erreur ${res.status}`);
          const st = await readJson<Record<string, unknown>>(res); // B0g: JSON only
          if (!st) throw new Error(unreachableText(res.status));
          keepBoard(resumed, st.header);
          onSession(st);
          onSource(st.source as Record<string, unknown> | null);
          setOpening((o) => ({ ...o, hello: String(st.hello ?? "") || "Bonjour !", wait: String(st.wait ?? ""), start: Array.isArray(st.start) ? (st.start as string[]) : [] }));
          const kept = loadKept(window.localStorage, resumed);
          events.current = kept.events as FilEvent[];
          const steps = (st.steps ?? []) as { id: string }[];
          for (const step of steps.slice(0, -1)) begun.current.add(step.id); // their next is there
          dispatch({ type: "restore", id: resumed, mode: filModeOf(st.mode), header: st.header as never, steps: steps as never, hidden: kept.hidden, started: !!st.started, revision: revisionOf(st), ...(st.pages && typeof st.pages === "object" ? { pages: st.pages as Record<string, string> } : {}), ...(st.ancres && typeof st.ancres === "object" ? { ancres: st.ancres as Record<string, string> } : {}) });
          if (st.started) return;
          since = Number(st.events) || 0;
        }
        // R6 (point 47): the fonts, the choice of the document and the first name of the
        // account are waited for together (before, one after the other)
        const fonts = resumed ? Promise.resolve() : loadFonts().then(clearWidths);
        // B0g: the first name of the account (asked at the first sign-in) when none is set here
        const named = checkName(settings.name).name;
        const account = named ? Promise.resolve(named) : accountName();
        // D1: a document and no exercise chosen yet: the choice comes before any lesson (one
        // POST /generation/fil, after it); a notion named by the typed request: no choice
        const choosing = !resumed && req.lecture && req.exercice === undefined && req.mode !== "notion" ? documentChoice(req.lecture) : Promise.resolve(null);
        // R36: « Bonjour {prénom}, je prépare ton tableau » said at once on the loading screen
        // (a new lesson, voice on, no card of the tutors); not there in 1.5 s: nothing said
        if (!resumed && voiceRef.current && !cardAtStart.current) {
          greeted.current = account.then((name) => fetchHello(tutorRef.current, name ?? "")).then(async (parts) => {
            if (!parts) return false;
            for (const p of parts) await helloSay.current(p.url, p.text);
            return true;
          }).catch(() => false);
        }
        const [, got, prenom] = await Promise.all([fonts, choosing, account]);
        if (!resumed) dispatch({ type: "mode", mode: req.deroule });
        if (got && !got.notion && got.choix.length > 1) {
          setChoice(got.choix);
          return;
        }
        let partialId = ""; // C4: step 1 came by its first beat alone
        const first = () => {
          postedAt.current ??= performance.now();
          // D3: CGU of this version not accepted (409 `cgu`): « Les CGU ont changé », then again
          return withTerms(() => fetch("/api/generation/fil", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ ...(req.lecture ? { lecture: req.lecture, exercice: req.exercice, figure: req.figure, demande: req.statement || undefined } : { statement: req.statement }), mode: req.mode, level: req.level, stops: req.stops, fil_mode: req.deroule, voix_active: voiceRef.current, tuteur: tutorRef.current || undefined, prenom: prenom || undefined, delai_ms: stallMs ?? LIVE_STALL_MS, ...examBody(req.exam ?? null) }),
          }));
        };
        // S11g: a cut stream is followed again (GET …/flux), never asked again
        const again = (id: string, n: number) => fetch(`/api/generation/fil/${id}/flux?depuis=${n}`);
        if (resumed) setWatch((w) => ({ ...w, generating: true }));
        for await (const ev of followStart(first, again, resumed ? { id: resumed, since } : {})) {
          const type = (ev as { type: string }).type;
          setWatch((w) => watchStart(w, type, !!req.lecture));
          if (type === "attente") continue; // R8: the server still works (the delay restarts)
          if (type === "progression") {
            // G2: the pages being read, for the start screen (never a share)
            const pages = readProgress(ev);
            if (pages) setReadPages(pages);
            continue;
          }
          // S09: the document read; several exercises: the student picks one (the stream ends)
          if (type === "lecture") {
            onSource(ev as Record<string, unknown>);
            continue;
          }
          if (type === "notions") {
            // R4: the notions of the end card, named after the start (never waited for)
            const notions = strings((ev as { notions?: unknown }).notions);
            setSource((s) => (s ? { ...s, notions } : s));
            continue;
          }
          if (type === "choix") {
            setChoice(((ev as { exercises?: unknown }).exercises ?? []) as FoundExercise[]);
            continue;
          }
          if (type === "figure") {
            // S13k2: the statement refers to a figure the document does not hold: the tutor
            // says it and waits (« Ajouter la figure » / « Continuer sans »), nothing written
            setMissing(missingFigure(ev as Record<string, unknown>));
            continue;
          }
          if (type === "end" && ["choix", "figure"].includes(String((ev as { status?: unknown }).status))) continue;
          if (type === "end" && (ev as { status?: unknown }).status === "refus") {
            // S13k: forbidden content asked: a polite message, nothing written nor counted
            setRefused(String((ev as { message?: unknown }).message ?? "") || REFUSED);
            continue;
          }
          if (type === "session") {
            const id = String((ev as { id?: unknown }).id ?? "");
            onSession(ev as Record<string, unknown>);
            keepInUrl(id);
            session = id || session;
            const hello = String((ev as { hello?: unknown }).hello ?? "") || "Bonjour !";
            const wait = String((ev as { wait?: unknown }).wait ?? ""); // S11h
            setOpening((o) => ({ ...o, hello, wait }));
            // B0e: a slow database at the start: the balance is checked just after it; no
            // minutes left: the lesson stops with the usual card
            if ((ev as { controle?: unknown }).controle === "differe" && id) {
              // D4: stopped for the CGU: their window, then the lesson asked anew
              void lateCheck(id).then(async (code) => {
                if (code !== "cgu") return code && setGuard(code);
                if (!(await lateTerms(() => window.location.assign(lessonAgainUrl(window.location.href))))) setError(START_FAILED);
              });
            }
          }
          if (type === "temps") partialId = String((ev as { step?: { id?: unknown } }).step?.id ?? "");
          if (type === "step" && partialId && voiceRef.current && session) {
            // C4: the whole step 1 replaces its first beat (being played) only with its voice:
            // the board never holds a step whose voice is not there
            await wholeVoice(session, (ev as { step: unknown }).step);
            partialId = "";
          }
          if (type === "header") {
            const start = (ev as { start?: unknown }).start;
            setOpening((o) => ({ ...o, start: Array.isArray(start) ? (start as string[]) : [] }));
            keepBoard(session, (ev as { header?: unknown }).header);
          }
          dispatch(ev as unknown as FilAction);
        }
      } catch (e) {
        const m = (e as Error).message;
        const refusal = refusalOf(m);
        if (refusal) {
          setGuard(refusal);
          return;
        }
        setError(startErrorText(m, { expired: EXPIRED, [EXPIRED]: EXPIRED, cut: CUT }));
      }
    })();
  }, [req, resumed]); // eslint-disable-line react-hooks/exhaustive-deps -- R8: stallMs comes from the URL, fixed

  /** C4: the voice of the whole step 1, fetched before it replaces its first beat. */
  const wholeVoice = async (id: string, step: unknown) => {
    const sig = stepSig(step as Parameters<typeof stepSig>[0]);
    const stepId = String((step as { id?: unknown }).id ?? "");
    askedVoice.current.set(stepId, sig);
    const fetched = (async (): Promise<StepVoice | "none"> => {
      try {
        // R14: a 5xx or a network cut tried again twice, then the step plays without sound
        const res = await fetchAgain(() => fetch(`/api/generation/fil/${id}/voix/${encodeURIComponent(stepId)}`));
        return res.ok ? readStepVoice(await res.json(), sig) : "none";
      } catch {
        return "none"; // network error: the step plays without sound, the lesson goes on
      }
    })();
    // R34 (point 5): a voice that does not come never holds the board: after STEP_VOICE_WAIT_MS
    // the step plays with the sound of its beats already said (F1), the others with subtitles
    const got = await orLate(fetched, STEP_VOICE_WAIT_MS);
    if (got === "late") {
      console.warn(`[griboard] voix ${stepId} : en retard, l'étape continue sans elle`);
      const old = voicesNow.current.get(stepId);
      if (askedVoice.current.get(stepId) === sig) setVoices((m) => new Map(m).set(stepId, lateVoice(step as Parameters<typeof stepSig>[0], sig, old)));
      void fetched.then((v) => {
        // taken when it comes, if the step has not started yet (never changed under the student)
        if (askedVoice.current.get(stepId) === sig && !shown.current.has(stepId)) setVoices((m) => new Map(m).set(stepId, v));
      });
      return;
    }
    setVoices((m) => new Map(m).set(stepId, got));
  };

  /** C4: a stage of the start seen here (once), told to the API (journal, /cout). */
  const reportSeen = (quoi: "mot" | "etape1") => {
    const id = now.current.id;
    const at = postedAt.current;
    if (!id || at === null || seenSent.current.has(quoi)) return;
    seenSent.current.add(quoi);
    void sendSoft(`/api/generation/fil/${id}/depart`, { quoi, depuis_ms: Math.round(performance.now() - at) }); // R14: tried again
  };

  /** S11g: what a page loaded again needs, kept in the browser. */
  const keep = useCallback(() => {
    const id = now.current.id;
    if (id) saveKept(window.localStorage, id, { events: events.current, hidden: now.current.hidden });
  }, []);
  // SN4: a copy of the lesson written so far (header and steps), read again once the API has
  // forgotten it (lib/lesson/revisit.ts)
  // R27: the answer zones the student took away (their cross) are left out of the copy
  const [removed, setRemoved] = useState<ReadonlySet<string>>(() => new Set());
  useEffect(() => {
    if (!fil.id || !fil.header || !fil.steps.length) return;
    const out = (r: Record<string, string> | undefined) => (r ? Object.fromEntries(Object.entries(r).filter(([k]) => !removed.has(k))) : undefined);
    const ancres = out(fil.ancres);
    const pages = out(fil.pages);
    const zones = { ...(ancres ? { ancres } : {}), ...(pages ? { pages } : {}) }; // B2
    const kept = withoutSteps({ header: fil.header, steps: fil.steps }, removed);
    keepLesson(window.localStorage, fil.id, { ...kept, ...(zones.ancres || zones.pages ? { fil: zones } : {}) });
  }, [fil.id, fil.header, fil.steps, fil.ancres, fil.pages, removed]);
  useEffect(() => keep(), [fil.hidden, keep]);
  // R2 (test of 10/12, point 35; SEO1): the tab says the title of the board (changed too when
  // another notion is asked in the middle of the lesson)
  useTabTitle(fil.header?.title);

  /** The step after `after` (`mode`: the student changed it), or a mini-step for `question`. */
  // X1c: the steps of an exercise wait for the tutor's « On passe en mode où tu participes. »
  // (the model is asked at once, only their display waits)
  const gate = useRef<Promise<unknown>>(Promise.resolve());
  const call = useCallback(async (after: string, hold: boolean, extra: { mode?: FilMode; question?: string; absents?: string[]; soft?: boolean } = {}) => {
    const id = now.current.id;
    if (!id || !after) return;
    dispatch({ type: "ask", at: after, hold });
    const seq = ++calls.current;
    latest.current.set(after, seq); // an older answer about `after` is out of date
    const kind = extra.question ? "question" : "suite";
    const body = extra.question
      ? { after, text: extra.question, events: events.current }
      : { after, events: events.current, voix_active: voiceRef.current, attendu: awaitedNow(hold, nearEnd.current, after), ...(extra.mode ? { mode: extra.mode } : {}), ...(extra.absents ? { absents: extra.absents } : {}) };
    try {
      // F1: the next step read line by line: each beat played as soon as it is written (with
      // its voice: the board never holds a beat whose voice is not there), the whole step after
      let beats: Promise<void> = Promise.resolve();
      let partial = false;
      const onTemps = (line: Record<string, unknown>) => {
        if (line.type !== "temps") return;
        beats = beats.then(async () => {
          if (latest.current.get(after) !== seq) return; // out of date: a later call gives it
          const action = filTemps("suite", after, line);
          if (!action || action.type !== "temps") return;
          if (voiceRef.current) await wholeVoice(id, action.step);
          await gate.current;
          if (latest.current.get(after) !== seq) return;
          partial = true;
          dispatch(action);
        });
      };
      const send = () =>
        kind === "suite" && STREAM_STEPS
          ? postLines(`/api/generation/fil/${id}/suite/flux`, body, onTemps)
          : post(`/api/generation/fil/${id}/${kind}`, body);
      // S13z: a passing failure of the next step (500, network) is tried again once, unseen
      const out = kind === "suite" ? await twice(send, { onRetry: (reason) => reportRetry(id, reason, after) }) : await send();
      await beats;
      if (partial && out.type === "step" && voiceRef.current && latest.current.get(after) === seq) {
        await wholeVoice(id, out.step); // F1: the whole step replaces its beats with its voice
      }
      if (out.status === 404) {
        setError(EXPIRED); // S11g: never started again by itself
        keepBoardState(id, loadLesson(window.localStorage, id) ? "a_relire" : "expiree"); // SN4
      }
      await gate.current;
      const answer = filAnswer(kind, after, out, hold, latest.current.get(after) !== seq);
      // R36 (R35 point 7): a change of mode refused never stops the lesson (the mode is the
      // player's already; the step prepared next keeps its text)
      if (extra.soft && answer.type === "failed" && out.status !== 404) {
        console.warn(`[griboard] changement de mode après ${after} refusé (${answer.reason}) : la leçon continue`);
        dispatch({ type: "dropped", hold });
      } else dispatch(answer);
    } catch (e) {
      if (extra.soft) {
        console.warn(`[griboard] changement de mode après ${after} : ${(e as Error).message}`);
        dispatch({ type: "dropped", hold });
      } else dispatch({ type: "failed", reason: (e as Error).message, hold });
    }
  }, []);

  /** S13e / R42: the step after `stepId` asked once (never during the opening). */
  const askAhead = (stepId: string) => {
    if (OPENING.has(stepId)) return; // S11g2: nothing is asked during the opening
    if (begun.current.has(stepId)) return;
    begun.current.add(stepId);
    // S13b: a mini-step that cut a step: its rest comes next (already there), the step after
    // the rest is asked when the rest starts
    if (now.current.steps.some((st) => st.id === `${stepId}t`)) return;
    aheadPending.current.add(stepId);
    void call(stepId, false).finally(() => aheadPending.current.delete(stepId));
  };
  /** R47 (review V5, point 6): the step being played is in its last seconds: the step after
   * it, asked ahead without its voice, is about to be needed: asked again, awaited (its beats
   * and their voice, as they come). */
  const nearStepEnd = (stepId: string) => {
    nearEnd.current.add(stepId);
    if (askAgainNearEnd(aheadPending.current, stepId)) void call(stepId, false);
    else askAhead(stepId);
  };

  // C3: the step prepared after the one being played relies on an element the student erased
  // (a new board revision): thrown away before it starts, asked again without it (the API is
  // told what is gone). A step already played once (a step played again) is never thrown away.
  useEffect(() => {
    if (!wiped.length || !fil.id) return;
    const i = fil.steps.findIndex((st) => st.id === playing.current);
    const next = i >= 0 ? fil.steps[i + 1] : undefined;
    if (!next || shown.current.has(next.id) || rejected.current.has(next.id) || /^q\d+t?$/.test(next.id)) return;
    const gone = missingOnBoard(next, wiped);
    if (!gone.length) return;
    rejected.current.add(next.id);
    console.info(`[griboard] étape ${next.id} jetée : elle utilise ${gone.join(", ")}, effacé(s)`);
    dispatch({ type: "reject", step: next.id });
    void call(fil.steps[i].id, true, { absents: gone });
  }, [wiped, fil.steps, fil.id, call]);

  const pendingQuestion = useRef(""); // S11h: asked during the opening, sent when step 1 starts
  /** A mini-step for the question `text` after the step `at`. */
  const ask = (at: string, text: string) => {
    void call(at, true, { question: text }); // the API adds the question to the events
    events.current = [...events.current, { step: at, kind: "question", text }];
    keep();
  };

  // S11c: the voice of each step received (again when the step was written again)
  const mode = req?.mode ?? "exercise";
  // V1: the programme only written (not read) when step 1 is ready; the choice is kept once the
  // programme has begun (the one being played, never changed under it)
  const step1Ready = quietProgramme(fil.steps[0], (id) => !voiceOn || voices.has(id));
  const quiet = quietPlan ?? step1Ready;
  const board = useMemo(() => openingScenario(fil, opening, { mode }, quiet), [fil, opening, mode, quiet]);
  const sigs = useMemo(() => new Map((board?.steps ?? []).map((st) => [st.id, stepSig(st)])), [board]);
  useEffect(() => {
    if (!voiceOn || !fil.id) return;
    for (const [stepId, sig] of sigs) {
      if (askedVoice.current.get(stepId) === sig) continue;
      if (cutVoice.current.get(stepId) === sig) {
        // S13c: the voice of a cut step, already split (the board caught up with the cut)
        cutVoice.current.delete(stepId);
        askedVoice.current.set(stepId, sig);
        continue;
      }
      askedVoice.current.set(stepId, sig);
      (async () => {
        let got: StepVoice | "none" = "none"; // a failure: the step plays without sound
        try {
          // R36: the greeting already said on the loading screen: the opening's is only written
          if (stepId === ACCUEIL && !resumed && (await greeted.current)) {
            if (askedVoice.current.get(stepId) === sig) setVoices((m) => new Map(m).set(stepId, "none"));
            return;
          }
          // S11g2: the opening steps are said by the parts of the spoken start
          const part = OPENING.has(stepId) ? (stepId === ACCUEIL ? "_debut" : "_plan") : stepId;
          // R14 (retour 82: a 500 of the proxy on « _debut » stopped the lesson): tried again
          // twice; still failing, this time is shown with its subtitles only
          const asking = fetchAgain(() => fetch(`/api/generation/fil/${fil.id}/voix/${encodeURIComponent(part)}`), {
            onRetry: (reason, n) => console.warn(`[griboard] voix ${part} : nouvel essai ${n} (${reason})`),
          });
          // R34 (point 5): a step's voice that does not come never holds the board (the
          // opening's parts excepted: « Bonjour » and the programme have their own waits)
          const res = OPENING.has(stepId) ? await asking : await orLate(asking, STEP_VOICE_WAIT_MS);
          if (res === "late") {
            console.warn(`[griboard] voix ${part} : en retard, l'étape continue sans elle`);
            if (askedVoice.current.get(stepId) === sig) setVoices((m) => new Map(m).set(stepId, "none"));
            void asking.then(async (late) => {
              const v = late.ok ? readStepVoice(await late.json(), sig) : "none";
              if (v !== "none" && askedVoice.current.get(stepId) === sig && !shown.current.has(stepId)) setVoices((m) => new Map(m).set(stepId, v));
            }).catch(() => undefined);
            return;
          }
          if (res.ok) got = readStepVoice(await res.json(), sig);
          else if (passingStatus(res.status)) console.warn(`[griboard] voix ${part} : sans voix (erreur ${res.status})`);
        } catch {
          // network error: no sound for this step, the lesson goes on
        }
        if (askedVoice.current.get(stepId) !== sig) return; // written again meanwhile
        setVoices((m) => new Map(m).set(stepId, got));
      })();
    }
  }, [sigs, voiceOn, fil.id, voiceGen, resumed]);

  // each change: the lesson received so far is prepared again, on what was played
  useEffect(() => {
    const scenario = board;
    if (!scenario || !font) return;
    const seq = ++asked.current;
    const rev = fil.rev;
    (async () => {
      let passing = true; // R14: a 5xx or the network (not a layout refused by the validator)
      try {
        // R14 (retour 82): a 500 of the proxy tried again twice, after a short delay
        const res = await fetchAgain(
          () => fetch(preparerUrl(font, true), { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(scenario) }),
          { onRetry: (reason, n) => console.warn(`[griboard] préparation : nouvel essai ${n} (${reason})`) },
        );
        passing = passingStatus(res.status);
        // B0g (test of 10/12): a bare « Internal Server Error » of the proxy is not JSON
        const body = await readJson(res);
        if (!body) throw new Error(unreachableText(res.status));
        // S13n: the HTTP code and the validator's first problem, never thrown away
        if (!res.ok || !body.scenario || !body.layout) throw new Error(prepErrorText(res.status, body));
        prepRounds.current = 0;
        if (seq <= applied.current) return;
        applied.current = seq;
        if (!startedAt.current) startedAt.current = Date.now();
        setPrepared({ ...body, rev });
        setPrepFailed("");
      } catch (e) {
        const message = (e as Error).message || "préparation : erreur";
        if (passing && prepRounds.current < PREP_ROUNDS) {
          // R14: the lesson goes on with the layout it has (or Gribou's screen waits); the whole
          // lesson received so far is laid out again a little later, or by the next revision
          prepRounds.current += 1;
          console.warn(`[griboard] préparation manquée (${message}) : la leçon continue, nouvel essai`);
          window.setTimeout(() => {
            if (seq === asked.current) setPrepTry((t) => t + 1);
          }, PREP_AGAIN_MS);
          return;
        }
        prepRounds.current = 0;
        if (!applied.current) setError(message);
        else if (seq === asked.current) setPrepFailed(message); // the lesson may wait for it
      }
    })();
  }, [fil.rev, font, opening, prepTry, quiet]); // eslint-disable-line react-hooks/exhaustive-deps -- the steps of this revision

  /** S11d: another tutor during the lesson: its voice for the steps not begun yet. */
  const changeTutor = async (id: string) => {
    const lesson = now.current.id;
    if (!lesson || !id || id === tutorRef.current) return;
    tutorRef.current = id;
    const out = await post(`/api/generation/fil/${lesson}/tuteur`, { tuteur: id });
    const got = (out as { tutor?: Tutor }).tutor;
    if (got?.id) {
      setTutor(got);
      const rhythm = readRhythm((got as { rhythm?: unknown }).rhythm); // SN3
      setVoicePauses((old) => ({ ...old, rhythm }));
    }
    // R15 (retour 86): the welcome (and the programme) already begun is never asked again in
    // the new voice: « Bonjour » is said once, never again before step 1
    for (const stepId of [...askedVoice.current.keys()]) {
      if (!begun.current.has(stepId) && !openingSaid.current.has(stepId)) askedVoice.current.delete(stepId);
    }
    setVoiceGen((g) => g + 1);
  };
  const openingSaid = useRef(new Set<string>()); // R15: the opening steps begun
  /** S14d: the card of the tutors is over: the choice is kept in the browser; another tutor
   * than the one the lesson started with: its voice says « Bonjour » (the voices already
   * fetched are dropped and asked again), then the lesson starts. */
  const closeCard = async (id: string, clicked: boolean) => {
    if (id) {
      saveSettings(window.localStorage, { ...loadSettings(window.localStorage), tutor: id });
      // the session comes with the first event of the start (the tutor it began with)
      await waitFor(() => now.current.id, 8000);
      if (now.current.id && id !== tutorRef.current) {
        setVoices(new Map());
        await changeTutor(id).catch(() => undefined);
      }
      setTutorPick(id); // the settings of the lesson follow (after the change: asked once)
    }
    setCardOpen(false);
  };

  /** S11d: a short phrase of the tutor, in its voice (cached; said at once when missing). */
  const relance = async (situation: Situation, onStart: () => void = tutorStarts): Promise<string> => {
    if (!voiceRef.current || !tutor) return "";
    const key = picker.current.key(tutor, situation);
    if (!key) return "";
    // S11e: the lesson waits for the phrase; a phrase that does not come soon is not said
    // S13i: asked in advance (`preload`) while Gribou reacts: taken from there
    const early = preloaded.current.get(`relance:${situation}`);
    preloaded.current.delete(`relance:${situation}`);
    const body = (await (early ?? fetchPhrase(tutor.id, key))) as { url?: unknown; text?: unknown } | null;
    audio.current ??= typeof Audio === "undefined" ? null : new Audio();
    const el = audio.current;
    const url = body?.url;
    const text = typeof body?.text === "string" ? body.text : "";
    if (el && typeof url === "string") await spoken.around(text, () => playPhrase(el, url, onStart));
    return text;
  };
  const fetchPhrase = (tutorId: string, key: string) =>
    fetch(phraseUrl(tutorId, key), { signal: AbortSignal.timeout(RELANCE_WAIT_MS) })
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null);
  /** S13i: what the tutor says after Gribou's reaction, made ready while Gribou speaks (the
   * phrase's address, and its sound in the browser cache): the tutor starts ≤ 300 ms after. */
  const preloaded = useRef(new Map<string, Promise<unknown>>());
  const warm = (url: string) => {
    if (typeof Audio === "undefined") return;
    const a = new Audio();
    a.preload = "auto";
    a.src = url;
  };
  const preload = (what: { url?: string; situation?: Situation }) => {
    if (!voiceRef.current) return;
    if (what.url) warm(what.url);
    if (what.situation && tutor) {
      const key = picker.current.key(tutor, what.situation);
      if (!key) return;
      const got = fetchPhrase(tutor.id, key).then((b: { url?: unknown } | null) => {
        if (typeof b?.url === "string") warm(b.url);
        return b;
      });
      preloaded.current.set(`relance:${what.situation}`, got);
    }
  };
  const tutorStarts = () => markDelay("tutorStart", "reactionEnd", "reactionToTutor");
  // F1: the acknowledgements of this tutor, fetched (and their sound loaded) once it is known:
  // said within the second, with no call when the moment comes
  const acks = useRef(new Map<Situation, { text: string; url: string }>());
  const ackGate = useRef(new AckGate());
  // Q7 (point 2): « Je prépare la réponse… », its variants fetched with the acknowledgements
  const prepares = useRef(new Map<string, { text: string; url: string }>());
  useEffect(() => {
    prepares.current = new Map();
    if (!tutor || !voiceOn) return;
    for (let i = 0; i < (tutor.relances?.[PREPARE] ?? 0); i++) {
      void fetchPhrase(tutor.id, `${PREPARE}.${i}`).then((b: { url?: unknown; text?: unknown } | null) => {
        if (typeof b?.url !== "string" || typeof b.text !== "string") return;
        prepares.current.set(`${PREPARE}.${i}`, { text: b.text, url: b.url });
      });
    }
  }, [tutor, voiceOn]); // fetched once per tutor
  useEffect(() => {
    acks.current = new Map();
    if (!tutor || !voiceOn) return;
    for (const situation of ACK_SITUATIONS) {
      if (!tutor.relances?.[situation]) continue;
      void fetchPhrase(tutor.id, `${situation}.0`).then((b: { url?: unknown; text?: unknown } | null) => {
        if (typeof b?.url !== "string" || typeof b.text !== "string") return;
        acks.current.set(situation, { text: b.text, url: b.url });
        warm(b.url);
      });
    }
  }, [tutor, voiceOn]);
  /** S13s: the hook on the subject (written at the click by the API), said once if it comes in
   * time; false: the caller says one generic sentence instead. */
  const hook = async (): Promise<boolean> => {
    if (!voiceRef.current || !fil.id) return false;
    const got = (await fetch(`/api/generation/fil/${fil.id}/accroche?attente=1.2`, { signal: AbortSignal.timeout(RELANCE_WAIT_MS) })
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)) as { text?: unknown; url?: unknown } | null;
    if (typeof got?.url !== "string" || typeof got.text !== "string" || !got.text) return false;
    await sayUrl(got.url, got.text);
    return true;
  };
  const handGen = useRef(0);
  const sayUrl = (url: string, text = "") => sayTutor(url, text);
  /** S12: a sentence of the model (a relance, the answer to a raised hand), in the tutor's voice. */
  const sayTutor = async (url: string, text = "") => {
    if (!voiceRef.current) return;
    audio.current ??= typeof Audio === "undefined" ? null : new Audio();
    const el = audio.current;
    if (el) await spoken.around(text, () => playPhrase(el, url, tutorStarts));
  };
  useEffect(() => {
    helloSay.current = sayTutor; // R36: the greeting said by the tutor's player (asked earlier)
  });
  /** S12b: one line of Gribou: its sound (karaoke in the subtitle), or, voice off, read. */
  const gribouSays = async (said: unknown, show: (l: GribouLine | null) => void, onStart?: () => void, read = false): Promise<boolean> => {
    const b = readSaid(said);
    if (!b) return true; // nothing to say: nothing cut
    if (!voiceRef.current || !b.url || typeof Audio === "undefined") {
      onStart?.();
      const t0 = performance.now();
      // R31: a reaction without sound is shown even with the subtitles off (`read`)
      show({ text: b.text, words: null, clock: () => (performance.now() - t0) / 1000, ...(read ? { read } : {}) });
      await new Promise((r) => window.setTimeout(r, Math.min(4000, 600 + b.text.length * 45)));
      spoken.note(b.text); // S13i: read aloud by the student, it is still not an answer
      return true;
    }
    gribouSpeaker.current ??= new Speaker(new Audio());
    const sp = gribouSpeaker.current;
    show({ text: b.text, words: wordsOf(b), clock: () => sp.time() }); // S13h: estimated (Gemini)
    const url = b.url;
    // S13i: never taken for the student; R17: false, cut by another voice (or the student);
    // a sound that fails is not a cut (the question goes on, as before)
    await spoken.around(b.text, () => sp.play(url, onStart));
    return !sp.cut;
  };
  const fetchSaid = (url: string, ms: number) =>
    fetch(url, { signal: AbortSignal.timeout(ms) }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  // S13j: the first cut-in of Gribou was slow (its phrases not yet made: Gemini ≈ 5 s): all its
  // phrases (opening, reactions) and the tutor's « D'accord… » are fetched at the start of the
  // lesson, during the welcome, and their sound loaded in the browser
  const warmedAll = useRef(false);
  useEffect(() => {
    if (warmedAll.current || !fil.id || !voiceOn || !tutor) return;
    const keys = gribouPick.current?.keys() ?? [];
    if (!keys.length) return;
    warmedAll.current = true;
    for (const key of keys)
      void fetchSaid(gribouUrl(key), GRIBOU_QUESTION_WAIT_MS).then((raw) => {
        const e = readSaid(raw);
        if (e?.url) warm(e.url);
      });
    preload({ situation: "ecoute" });
    for (const situation of ["entendu", "bonne_question"] as const) preload({ situation }); // S13r
  });
  /** S13h: Gribou's question made as soon as its step arrives (Gemini ≈ 5 s; cache by
   * fingerprint on the API side), not during its opening phrase. */
  const gribouQuestions = useRef(new Map<string, Promise<Said | null>>());
  const gribouPrepare = (stepId: string): Promise<Said | null> => {
    const ask = now.current.steps.find((st) => st.id === stepId)?.question?.ask ?? "";
    const key = `${now.current.id}/${stepId}/${ask}`; // a step written again: its new question
    let q = gribouQuestions.current.get(key);
    if (!q) {
      q = fetchSaid(`/api/generation/fil/${now.current.id}/gribou/${encodeURIComponent(stepId)}`, GRIBOU_QUESTION_WAIT_MS).then(readSaid);
      gribouQuestions.current.set(key, q);
      // S13p: checked when it comes: no sound (an error, a delay) is asked again at the
      // question (never a failure kept for good), its sound warmed in the browser
      void q.then((got) => {
        if (!got?.url) gribouQuestions.current.delete(key);
        else if (voiceRef.current) warm(got.url);
      });
    }
    // S13i: its opening phrase too (address and sound): Gribou cuts in without a blank
    if (!gribouEntries.current.has(stepId)) {
      const k = gribouPick.current?.entry();
      if (k) {
        gribouEntries.current.set(stepId, fetchSaid(gribouUrl(k), RELANCE_WAIT_MS).then((raw) => {
          const e = readSaid(raw);
          if (e?.url && voiceRef.current) warm(e.url);
          return raw;
        }));
      }
    }
    return q;
  };
  const gribouEntries = useRef(new Map<string, Promise<unknown>>());
  /** S12b: Gribou asks: an opening phrase (cached), then the question (made in advance); S13h:
   * not there ≈ 3 s after the opening phrase: the tutor says it. */
  const gribouAsk = async (stepId: string, show: (l: GribouLine | null) => void, turn?: GribouTurn): Promise<GribouAsked> => {
    const ready = gribouPrepare(stepId);
    // R17 (feedback 89): a late question waits for the voice playing to end (never cuts it)
    const still = turn?.still ?? (() => true);
    if (turn?.late && !(await waitTurn(still, () => floor.busy(), (ms) => new Promise((r) => window.setTimeout(r, ms))))) return "rien";
    return askQuestion(ready, {
      still,
      entry: async () => {
        let said = gribouEntries.current.get(stepId);
        if (!said) {
          const key = gribouPick.current?.entry();
          said = key ? fetchSaid(gribouUrl(key), RELANCE_WAIT_MS) : Promise.resolve(null);
        }
        const ok = await gribouSays(await said, show, () => markDelay("gribouStart", "tutorEnd", "tutorToGribou"));
        markDelay("entryEnd");
        return ok;
      },
      usable: (b) => !!b && (!voiceRef.current || !!b.url),
      gribou: (b) => gribouSays(b, show, () => markDelay("questionStart", "entryEnd", "entryToQuestion")),
      written: async () => {
        // S13i: not ready: the question written in Gribou's bubble at once (no tutor, no wait)
        const ask = now.current.steps.find((st) => st.id === stepId)?.question?.ask ?? "";
        return gribouSays({ text: ask, url: null }, show, () => markDelay("questionStart", "entryEnd", "entryToQuestion"));
      },
      wait: (ms) => new Promise((r) => window.setTimeout(r, ms)),
      // R35 (point 6): voice on, a question of Gribou is always said: awaited (written in its
      // bubble meanwhile), then asked again in the tutor's voice; written only after that
      voiced: () => voiceRef.current,
      waiting: () => {
        const ask = now.current.steps.find((st) => st.id === stepId)?.question?.ask ?? "";
        console.warn(`[griboard] question de Gribou ${stepId} : voix pas prête, on l'attend`);
        if (ask) show({ text: ask, words: null, clock: () => 0, read: true });
      },
      again: async () => {
        const url = `/api/generation/fil/${now.current.id}/gribou/${encodeURIComponent(stepId)}?par=tuteur`;
        const got = readSaid(await fetchSaid(url, GRIBOU_QUESTION_WAIT_MS));
        if (!got?.url) console.warn(`[griboard] question de Gribou ${stepId} : sans voix, écrite seulement`);
        return got;
      },
    });
  };
  /** S13h: Gribou's short reaction to a verdict (cached), in its voice. R31: from the cache
   * only (warmed at the start: never made now, no wait); not there, its text is read. */
  const gribouReact = async (verdict: Reaction, show: (l: GribouLine | null) => void) => {
    const key = gribouPick.current?.reaction(verdict);
    const got = key ? readSaid(await fetchSaid(cachedOnly(gribouUrl(key)), REACT_WAIT_MS)) : null;
    await gribouSays(got ?? { text: GRIBOU_FALLBACK[verdict], url: null, duration: 0, words: null }, show, undefined, true);
    markDelay("reactionEnd");
  };
  /** R31: the tutor's short reaction to a clicked choice, before the lesson goes on: from the
   * cache only (warmed at the start, never made now); its text is shown while it is said, or
   * read when it has no sound (voice off, not cached, the API late: a fallback text). */
  const choiceReact = async (situation: Situation, show: (l: GribouLine | null) => void) => {
    const sit = isReaction(situation) ? situation : "bonne";
    const key = tutor ? picker.current.key(tutor, situation) : null;
    const got = tutor && key ? readSaid(await fetchSaid(cachedOnly(phraseUrl(tutor.id, key)), REACT_WAIT_MS)) : null;
    const said = got ?? { text: TUTOR_FALLBACK[sit], url: null, duration: 0, words: null };
    const who = tutor?.name ?? "Tuteur";
    audio.current ??= typeof Audio === "undefined" ? null : new Audio();
    const el = audio.current;
    if (voiceRef.current && said.url && el) {
      const url = said.url;
      show({ text: said.text, words: wordsOf(said), clock: () => el.currentTime || 0, who });
      await spoken.around(said.text, () => playPhrase(el, url, tutorStarts));
      return;
    }
    const t0 = performance.now();
    show({ text: said.text, words: null, clock: () => (performance.now() - t0) / 1000, who, read: true });
    await new Promise((r) => window.setTimeout(r, readingMs(said.text)));
    spoken.note(said.text);
  };
  // R31: the tutor's reactions said (made once if missing) at the start of the lesson, their
  // sound loaded: at a clicked choice they come from the cache at once
  const warmedReactions = useRef("");
  useEffect(() => {
    if (!fil.id || !voiceOn || !tutor || warmedReactions.current === tutor.id) return;
    warmedReactions.current = tutor.id;
    for (const situation of ["bonne", "erreur"] as const) {
      for (let i = 0; i < (tutor.relances?.[situation] ?? 0); i++) {
        void fetchPhrase(tutor.id, `${situation}.${i}`).then((b: { url?: unknown } | null) => {
          if (typeof b?.url === "string") warm(b.url);
        });
      }
    }
  });
  /** S12: the answer to the question of `stepId`, judged by the API (code, then the model). */
  const judge = async (stepId: string, text: string, attempt: number, gribou = false, wrong = 0): Promise<Judged> => {
    const out = await post(`/api/generation/fil/${now.current.id}/reponse`, { step: stepId, text, attempt, gribou, faux: wrong });
    if (out.type === "plafond") return { type: "plafond", message: String(out.message ?? "") };
    if (out.type === "question") return { type: "question" }; // R12: asked as an intervention
    if (out.type !== "verdict") return { type: "verdict", verdict: null };
    return out as unknown as Judged;
  };
  /** S12: a raised hand; S13: any intervention. The tutor chooses: oral (said now), refocus
   * (said now) or board: a cached « Je te montre au tableau… », then a mini-step written in
   * background, played after the step being played. What was said joins the events. */
  const earlyCtx = useRef<{ sentence: string; beat: number | null; board: BoardItem[]; shown?: Presented }>({ sentence: "", beat: null, board: [] });
  const early = useRef<EarlyAnswer<Tape<Record<string, unknown>, Record<string, unknown>>> | null>(null);
  const earlyAnswer = () =>
    (early.current ??= new EarlyAnswer((text, signal) => {
      const c = earlyCtx.current;
      return askTape(text, c.sentence, c.beat, c.board, signal, true, c.shown);
    }, undefined, undefined, (tape) => {
      // S13y: prepared whole, then thrown away: not one of the student's exchanges, and the
      // mini-step it started is cancelled (a call still running is aborted: the API sees it)
      if (tape.done) void fetch(`/api/generation/fil/${now.current.id}/intervention/jetee`, { method: "POST" }).catch(() => undefined);
    }));
  /** S13v: the intervention asked, its lines recorded (played at the end of the speech). */
  // O1: the times of each oral intervention go to the API of this lesson
  useEffect(() => {
    // Q1: with the trace of the intervention (one request: the API keeps the times too)
    oralTimes.sink = (r) => {
      if (!now.current.id) return;
      postOralTrace(now.current.id, r, () => oralTimes.board?.());
      try {
        localStorage.setItem(LAST_TRACED, now.current.id); // the lesson /dev/traces opens
      } catch {
        // storage refused: /dev/traces asks for the id
      }
    };
    return () => {
      oralTimes.sink = null;
    };
  }, []);
  const askTape = (text: string, sentence: string, beat: number | null, board: BoardItem[], signal?: AbortSignal, early = false, shown?: Presented) => {
    const at = playing.current;
    // C3: the turn this answer is for: an early one takes the turn it will become
    const tour = early ? turns.current.next : turns.current.current;
    // V3: the speech path (INTERVENTION_MODE=parole): the sentences first, the actions after
    // AG1: the agent (TUTEUR_AGENT): every message is one turn of the agent (POST …/agent)
    const path = interventionUrl(interventionPath.current);
    return new Tape<Record<string, unknown>, Record<string, unknown>>((push) => postLines(`/api/generation/fil/${now.current.id}/${path}`, {
      after: at, text, sentence: sentence.slice(0, 400), events: events.current, beat,
      tableau: board.slice(-60), // S13v: what is drawn (data), to show it while answering orally
      early, // S13y: prepared from provisional words (may be thrown away)
      etat: shown, // I1: what was really presented (sentences said, element being written, question awaited)
      tour, // C3: an answer to an older turn changes nothing on the API either
    }, push, signal));
  };
  /** S13v: the student's provisional words (not an echo, no question « À toi » awaited): the
   * intervention prepared once they are stable (early.ts); never during the opening, never on a
   * single provisional word (technical, T12). I2: no small talk apart, everything goes there. */
  const heard = (text: string, sentence: string, beat: number | null, board: BoardItem[], shown?: Presented) => {
    if (!playing.current || text.trim().split(/\s+/).length < 2) return;
    // AG1 (AG0-audit § 4.3): no answer prepared from provisional words for the agent
    if (interventionPath.current === "agent") return;
    earlyCtx.current = { sentence, beat, board, shown };
    earlyAnswer().heard(text);
  };
  /** S13zb (moved out of `handUp` for R19): the plan rewritten after the step `at`. */
  const applyReplan = (at: string, plan: unknown) => {
    const replanned = plan as { plan?: unknown; titre?: unknown; coupe?: unknown } | null | undefined;
    if (!at || !Array.isArray(replanned?.plan) || !replanned.plan.length) return;
    const title = typeof replanned.titre === "string" ? replanned.titre.trim() : "";
    // R4 (night test, point 38): another notion: the step being played stops after the
    // sentence being said (its voice too), the new plan comes right after it. R6: the same
    // for a step made useless in the same notion (the plan sent back unchanged)
    const cut = readCut(replanned.coupe, at);
    if (cut) {
      const sig = stepSig(cut.step);
      const parts = splitVoice(voicesNow.current.get(at), { head: cut.step, tail: cut.step, beat: cut.beat }, { head: sig, tail: "" });
      if (parts) {
        cutVoice.current.set(at, sig);
        setVoices((m) => new Map(m).set(at, parts.head));
      }
    }
    const revision = revisionOf(replanned as Record<string, unknown>); // C3: the new plan revision
    dispatch({ type: "replan", after: at, plan: replanned.plan as never, ...(title ? { title } : {}), ...(cut ? { cut: cut.step } : {}), ...(revision !== undefined ? { revision } : {}) });
    // B0g: another notion asked: the board keeps its place in « Mes tableaux », new title
    if (title && now.current.id && now.current.header) keepBoard(now.current.id, { ...now.current.header, title });
    void call(at, true);
  };
  /** R19: a direct order carried out by the code: the API told (its turn, its state; the step
   * of « recommence l'étape N », the plan cut for « étape suivante »), never the model. A
   * sentence the API reads as no order (422), or that it cannot carry out: `modele`. */
  const orderTold = async (text: string, beat: number | null, delai: number | null, undone: boolean): Promise<OrderAnswer> => {
    const at = playing.current;
    if (!now.current.id) return { type: "error" };
    const tour = turns.current.begin(); // C3: an answer of an older turn is ignored after it
    oralTimes.attach(tour); // Q1: the trace of this order joins it on the API
    const out = await fetch(`/api/generation/fil/${now.current.id}/ordre`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texte: text, after: at ?? "", beat, tour, delai_ms: delai, remis_apres_ordre: undone }),
      signal: AbortSignal.timeout(ORDER_WAIT_MS),
    })
      .then((r) => (r.ok ? r.json() : r.status === 422 ? { type: "modele" } : null))
      .catch(() => null) as Record<string, unknown> | null;
    if (!out || (out.type !== "ordre" && out.type !== "modele" && out.type !== "stale")) return { type: "error" };
    if (out.type !== "ordre") return { type: out.type };
    if (out.plan) applyReplan(at, out.plan); // « étape suivante »: the step stops after its sentence
    return {
      type: "ordre",
      ...(typeof out.revenir === "string" && out.revenir ? { revenir: out.revenir } : {}),
      ...(typeof out.impossible === "string" && out.impossible ? { impossible: out.impossible } : {}),
    };
  };
  /** R19: the order joins the events (the tutor's decisions see it), with its confirmation. */
  const orderDone = (text: string, said: string) => {
    const at = playing.current;
    if (!at) return;
    events.current = [...events.current, { step: at, kind: "intervention", text, reply: said }];
    keep();
  };
  /** R19: the confirmation phrase of an order, in the tutor's voice (cached), not played. */
  const confirmPhrase = async (situation: Situation): Promise<{ text: string; url: string | null } | null> => {
    if (!voiceRef.current || !tutor) return null;
    const key = picker.current.key(tutor, situation);
    if (!key) return null;
    const body = (await fetchPhrase(tutor.id, key)) as { url?: unknown; text?: unknown } | null;
    if (typeof body?.text !== "string" || !body.text) return null;
    return { text: body.text, url: typeof body.url === "string" ? body.url : null };
  };
  const handUp = async (text: string, sentence: string, beat: number | null = null, board: BoardItem[] = [], shown?: Presented, live?: HandLive): Promise<HandReply> => {
    const at = playing.current;
    // S13u: the student spoke over this answer (onHush): its sentences still to come are dropped
    const gen = handGen.current;
    const sayUrl = (url: string, said = "") => (gen === handGen.current ? sayTutor(url, said) : Promise.resolve());
    if (!at) {
      // S11h: said during the opening (no step begun yet): nothing said now (I2: no cached
      // phrase; the listening sign shows it was heard). Technical: nothing has been presented
      // that the model could answer from. R21: kept by the lesson screen, which asks it again
      // the usual way when step 1 starts (before: sent here, its answer never shown)
      return { text: "", voiceUrl: null, said: true, kept: true };
    }
    // C3: a new turn; an answer to it that comes after a later turn began is ignored
    const turn = turns.current.begin();
    oralTimes.attach(turn); // O1: an oral intervention: its times join this turn on the API
    const ignored: HandReply = { text: "", voiceUrl: null, said: true, ask: false };
    // I2: no cached reaction: the decision first, then its first sentence said as soon as it is
    // written (an informative one); until then the listening sign is not verbal
    let first: Promise<void> = Promise.resolve();
    // F1: nothing heard of the answer ACK_AFTER_MS after the end of the speech: a short phrase
    // of its kind, cached (never twice in a row; a direct order never comes here)
    const kind = ackKind(text);
    const ack = kind ? acks.current.get(ackSituation(kind)) : undefined;
    let acked = false;
    let ackTimer: number | undefined;
    const preparing = new WaitPhrases(); // Q7
    if (ack && voiceRef.current && ackGate.current.may(kind)) {
      ackTimer = window.setTimeout(() => {
        ackTimer = undefined;
        if (gen !== handGen.current) return;
        acked = true;
        first = first.then(async () => {
          oralTimes.mark("accuse"); // F1: the first reaction heard
          await sayUrl(ack.url, ack.text);
        });
        // Q7: the first sentence still late after the acknowledgement: « Je prépare la
        // réponse… » (at 4 s, then 9 s from the end of the speech; a variant never twice in a row)
        preparing.start(prepareDelays(true, oralTimes.elapsed()), () => {
          const key = tutor ? picker.current.key(tutor, PREPARE) : null;
          const phrase = key ? prepares.current.get(key) : undefined;
          if (phrase) first = first.then(() => sayUrl(phrase.url, phrase.text));
        }, () => gen === handGen.current);
      }, ackDelay(oralTimes.elapsed()));
    }
    const stopAck = () => {
      if (ackTimer !== undefined) window.clearTimeout(ackTimer);
      ackTimer = undefined;
      preparing.stop(); // Q7: the answer itself is there
    };
    // S13v: prepared while the student spoke (same final words), else asked now
    const tape = earlyAnswer().take(text) ?? askTape(text, sentence, beat, board, undefined, false, shown);
    // V3: the speech path: each sentence said as soon as it comes (karaoke in the answer's
    // line), the board acts at the end of the sentence being said, a mini-step stops the speech
    const speech = paroleMode.current
      ? new SpeechTurn({
          say: async (line: SaidLine) => {
            await first; // an acknowledgement already begun ends first
            if (gen !== handGen.current) return;
            if (speech?.said.length === 1) {
              markDelay("firstAnswer", "speechEnd", "speechToFirstAnswer", true);
              oralTimes.mark("premiere_phrase"); // O1: the first sentence of the speech
            }
            live?.said(line.text);
            if (line.url && voiceRef.current) await sayUrl(line.url, line.text);
            else await new Promise((res) => window.setTimeout(res, readMs(line.text)));
          },
          act: async (line) => {
            if (gen === handGen.current) await live?.acts(line.acts);
          },
        })
      : null;
    const onLine = (line: Record<string, unknown>) => {
      if (speech && (line.type === "phrase" || line.type === "actions")) {
        stopAck(); // F1: the answer itself is there
        speech.line(line);
        return;
      }
      if (speech && line.type === "outil") {
        // AG1: a tool of the agent: its board acts at the end of the sentence being said, a
        // mini-step stops the sentences not begun; the rest of its effect comes with `fin`
        stopAck();
        const tool = readTool(line);
        if (tool) speech.actions(tool);
        return;
      }
      if (line.type === "forme" && (line.forme === "tableau" || line.forme === "autrement")) {
        stopAck(); // F1: a phrase of its own comes with the page
        setAnnexWait(line.forme === "autrement" ? "Autrement" : "Ta question");
      }
      // S13r: the first sentence of an oral answer, said as soon as it is written; the answer's
      // own voice is then the rest only
      if (line.type === "debut" && typeof line.text === "string") {
        stopAck(); // F1: the answer itself is there
        const said = line.text;
        const url = (line.voice as { url?: unknown } | null | undefined)?.url;
        first = first.then(async () => {
          markDelay("firstAnswer", "speechEnd", "speechToFirstAnswer", true);
          oralTimes.mark("premiere_phrase"); // O1: the first sentence, before the decision is whole
          if (typeof url === "string") await sayUrl(url, said);
        });
      }
    };
    let out = await tape.play(onLine);
    if (speech) out = finAnswer(out); // V3: `fin` read as the answer of …/intervention
    stopAck(); // F1: the decision is whole: its answer comes now
    ackGate.current.done(acked);
    oralTimes.mark("decision"); // O1: the decision received whole
    // S13y: too many answers thrown away for this question: asked now, with the final words
    if (out.type === "refus") out = await askTape(text, sentence, beat, board, undefined, false, shown).play(onLine);
    // S13ze: the answer was lost on its way (stream cut, error of the API): its cause is logged
    // and it is asked once more; lost again: a fault, the lesson waits (I2: never resumes alone)
    if (lostAnswer(out) && gen === handGen.current) {
      console.warn(`[griboard] réponse perdue (${lostCause(out)}) : redemandée`);
      out = await askTape(text, sentence, beat, board, undefined, false, shown).play(onLine);
      if (speech) out = finAnswer(out);
      if (lostAnswer(out)) console.warn(`[griboard] réponse perdue une 2e fois (${lostCause(out)})`);
    }
    await first;
    // V3: Gribou and the rest of the answer wait for the end of the speech (`fin`, R27)
    if (speech) await speech.idle();
    // C3: a late answer (the student spoke again meanwhile, or the API says it is of an older
    // turn): nothing of it is said, done or kept
    if (out.type === "stale" || turns.current.late(turn)) {
      console.info(`[griboard] réponse d'un ancien tour ignorée (tour ${turn}, actuel ${turns.current.current})`);
      setAnnexWait(null);
      return ignored;
    }
    if (!(out.type === "intervention" && (out.forme === "tableau" || out.forme === "autrement"))) setAnnexWait(null);
    // V3: the cached phrase that announces the action done (the speech never announces one)
    const fait = speech && out.type === "intervention" ? readFait(out) : null;
    const sayFait = async () => {
      if (!fait || gen !== handGen.current) return;
      live?.said(fait.text);
      if (fait.url && voiceRef.current) await sayUrl(fait.url, fait.text);
    };
    // X1: « oui » / « non » to the practice exercise offered, read by the API's code (step 0)
    if (out.type === "intervention" && (out.entrainement === "oui" || out.entrainement === "non" || out.entrainement === "enonce")) { // R48: "enonce", one more exercise asked
      events.current = [...events.current, { step: at, kind: "intervention", text, reply: "" }];
      keep();
      const practiceWish = typeof out.entrainement_precision === "string" ? out.entrainement_precision : ""; // X1b
      return { text: "", voiceUrl: null, said: true, ask: false, practice: out.entrainement, practiceWish };
    }
    // R18: the answer to « On reprend ? » read by the tutor: « oui » / « non » (a question goes on)
    const resume = out.type === "intervention" ? resumeOfDecision(out.reprendre) : null;
    if (resume === "go" || resume === "hold") {
      events.current = [...events.current, { step: at, kind: "intervention", text, reply: "" }];
      keep();
      return { text: "", voiceUrl: null, said: true, resume, ask: false };
    }
    // I2: the decision validated by the API; anything else (a cut stream, an error) does nothing
    const decision = readDecision(out.type === "intervention" ? out.decision : null);
    // R2: `ask` false: the decision says it was no question (never pinned « Ta question »)
    const acts = {
      slower: decision.actions.includes("ralentir"), faster: decision.actions.includes("accelerer"), ask: askedQuestion(decision) ?? undefined, ...boardActs(out),
      // R19: not understood (a clarification asked) or failed: the sentence said stays 6 s
      ...(decision.reponse === "preciser" || out.type !== "intervention" ? { unclear: true } : {}),
    };
    if (speech?.acted) delete acts.acts; // V3: carried out at the end of their sentence already
    // S13zb: the plan rewritten: the steps received after `at` are thrown away, the new next
    // step (its first beat strikes the useless lines and writes the new ones) asked at once.
    // C1 (I2): whatever the form of the answer (oral, board, another way)
    const replanFrom = (plan: unknown) => applyReplan(at, plan);
    if (out.type === "intervention" && out.forme === "autrement" && at) {
      // S13b: the model chose to explain another way: the same way as the button, no cached phrase
      events.current = [...events.current, { step: at, kind: "intervention", text, reply: "" }];
      keep();
      replanFrom(out.plan);
      await miniNow(at);
      return { text: String(out.dit ?? ""), voiceUrl: null, forme: "autrement" };
    }
    if (out.type === "intervention" && decision.reponse === "taire") {
      // I2: nothing to say (« ok », « attends, je note »): silence; the lesson goes on by itself
      // only when the decision says so (a pause stays a pause)
      events.current = [...events.current, { step: at, kind: "intervention", text, reply: "" }];
      keep();
      // R6: « on avance » said alone: the step may stop at the end of the sentence being said
      replanFrom(out.plan);
      return { text: "", voiceUrl: null, said: true, hold: !!waitsAfter(decision, ""), ...acts, ask: false };
    }
    const voice = out.voice as { url?: unknown } | null | undefined;
    const fault = out.type !== "intervention" && out.type !== "plafond";
    // R10 (feedback 68, exception): a board of « Mon examen »: another notion of the page asked:
    // « D'accord, on passe à … », then its own board of the page opens (one board a notion)
    if (out.type === "intervention" && typeof out.examen_rang === "number" && req?.exam) {
      events.current = [...events.current, { step: at, kind: "intervention", text, reply: String(out.dit ?? "") }];
      keep();
      const url = typeof voice?.url === "string" ? voice.url : null;
      if (url) await sayUrl(url, String(out.dit ?? ""));
      void openExamNotion(req.exam, out.examen_rang, now.current.id);
      return { text: url ? "" : String(out.dit ?? ""), voiceUrl: null, said: !!url, hold: true, leaves: true, ask: false }; // R33: the page is left
    }
    // V3: an action without a word (the speech empty): its cached phrase says it
    const said = String(out.type === "plafond" ? out.message : out.dit ?? "") || (speech && out.type === "intervention" ? fait?.text ?? "" : HAND_FAULT);
    const forme = out.forme === "tableau" || out.forme === "recentrer" ? out.forme : "orale";
    if (out.type === "intervention") {
      events.current = [...events.current, { step: at, kind: "intervention", text, reply: said }];
      keep();
      replanFrom(out.plan);
    }
    if (out.type === "intervention" && forme === "tableau" && at) {
      // S13j: answered at once (the step cut after the beat being played), never after the
      // step: before, the lesson went on and the answer came much later
      // F1: no second phrase after the acknowledgement
      // V3: the speech said, the cached « fait_ecrire » announces the mini-step
      const [, shown] = await Promise.all([speech ? sayFait() : acked ? Promise.resolve("") : relance("tableau"), miniNow(at)]);
      // S13q: the student closed the page before it came: nothing more is said
      if (annexClosed.current) return { text: "", voiceUrl: null, forme };
      // S13o: no page after all (refused, error): said aloud, never a voice over an empty page
      if (!shown) return { text: `Je te l'explique à l'oral. ${said}`, voiceUrl: typeof voice?.url === "string" ? voice.url : null, forme: "orale", ...(speech ? { spoken: true } : {}) };
      return { text: said, voiceUrl: null, forme, ...(speech ? { spoken: true } : {}) };
    }
    // S13d: the check (said at the end of `dit`) and the transition back to the lesson
    const back = out.reprise_voice as { url?: unknown } | null | undefined;
    // V3: said sentence by sentence already; the action done announced (retour, programme)
    if (speech && !fault) await sayFait();
    if (speech && gen === handGen.current) live?.said(said);
    return {
      text: said,
      voiceUrl: typeof voice?.url === "string" ? voice.url : null,
      forme,
      show: Array.isArray(out.montrer) ? out.montrer.filter((x): x is string => typeof x === "string") : undefined,
      erase: out.type === "intervention" ? readErase(out.effacer) : undefined, // I3: erased as it is said
      check: typeof out.verifie === "string" && out.verifie ? out.verifie : undefined,
      back: typeof out.reprise === "string" && out.reprise ? { text: out.reprise, voiceUrl: typeof back?.url === "string" ? back.url : null } : undefined,
      // I2: the decision says whether the lesson resumes; a fault or an invalid decision waits
      // R10 (feedback 65): it goes on by itself unless paused, asked to wait, or a question asked
      hold: out.type === "plafond" ? false : fault || !!waitsAfter(decision, said, typeof out.verifie === "string" ? out.verifie : ""),
      asks: !fault && out.type !== "plafond" && waitsAfter(decision, said, typeof out.verifie === "string" ? out.verifie : "") === "question",
      quick: quickOf(out.reponses_rapides), // A1: two short answers under the tutor's question
      ...acts,
      // V3: no voice to play again, no reading time; « je sais pas » a second time: the solution
      ...(speech && out.type === "intervention" ? { spoken: true, ...(out.solution === true ? { solution: true } : {}) } : {}),
    };
  };
  /** S13b: a mini-step asked at once (« Autrement », an action on a block): fetched, the step
   * cut at the beat being played (its voice too), dispatched; resolves once it is there. S13m:
   * it is played on an annex page (laid out by the API), no more a line to its block. */
  /** C3: « annule » after a jump forward: the API gives back the plan after `from` as it was
   * (a new revision), the step after `from` is asked again; false when it could not. */
  const planBack = async (from: string, before: string[]): Promise<boolean> => {
    if (!now.current.id) return false;
    const out = await post(`/api/generation/fil/${now.current.id}/plan/retour`, { after: from, titres: before }).catch(() => ({ type: "error" }) as Record<string, unknown>);
    if (out.type !== "plan" || !Array.isArray(out.plan) || !out.plan.length) return false;
    const revision = revisionOf(out);
    dispatch({ type: "replan", after: from, plan: out.plan as never, ...(revision !== undefined ? { revision } : {}) });
    begun.current.add(from);
    void call(from, true);
    return true;
  };
  /** X1: « oui » to the practice exercise offered at the end of the board: the API adds its
   * steps after the last one (a new revision); the statement asked at once (/suite). */
  // X1b: `wish` (« plus difficile ») goes with it; the API turns « J'écoute » into « Je participe »
  // R48: `alone` (asked in the student's words): the statement alone, one step
  const practice = async (wish = "", before?: Promise<unknown>, alone = false): Promise<boolean> => {
    const at = playing.current;
    if (!now.current.id || !at) return false;
    gate.current = (before ?? Promise.resolve()).catch(() => undefined); // X1c
    const out = await post(`/api/generation/fil/${now.current.id}/entrainement`, { after: at, ...(wish ? { precision: wish } : {}), ...(alone ? { seul: true } : {}) }).catch(() => ({ type: "error" }) as Record<string, unknown>);
    if (out.type !== "plan" || !Array.isArray(out.plan) || !out.plan.length) return false;
    if (out.mode === "interactif" || out.mode === "expose") dispatch({ type: "mode", mode: out.mode });
    const revision = revisionOf(out);
    dispatch({ type: "replan", after: at, plan: out.plan as never, ...(revision !== undefined ? { revision } : {}) });
    setEnded(false);
    void call(at, true);
    return true;
  };
  /** R48: the correction of the exercise asked at the end of the board (`question`: its number,
   * 0: the whole): the API adds its step after the last one (a new revision), asked at once. */
  const correction = async (question: number): Promise<boolean> => {
    const at = playing.current;
    if (!now.current.id || !at) return false;
    const out = await post(`/api/generation/fil/${now.current.id}/correction`, { after: at, question }).catch(() => ({ type: "error" }) as Record<string, unknown>);
    if (out.type !== "plan" || !Array.isArray(out.plan) || !out.plan.length) return false;
    const revision = revisionOf(out);
    dispatch({ type: "replan", after: at, plan: out.plan as never, ...(revision !== undefined ? { revision } : {}) });
    setEnded(false);
    void call(at, true);
    return true;
  };
  const miniNow = async (at: string): Promise<boolean> => {
    annexClosed.current = false;
    dispatch({ type: "ask", at, hold: true });
    const id = now.current.id;
    // F1: the mini-step read line by line: each beat played as soon as it is written
    let beats: Promise<void> = Promise.resolve();
    let partial = false;
    let cutDone = false;
    const cutVoices = (body: Record<string, unknown>) => {
      // S13b: the voice of the step cut, split once (its beats, then the whole mini-step)
      const split = body.split as Split | undefined;
      if (cutDone || !split?.head || !split.tail) return;
      cutDone = true;
      const sigs = { head: stepSig(split.head), tail: stepSig(split.tail) };
      const parts = splitVoice(voicesNow.current.get(at), split, sigs);
      if (parts && (split as { relance?: unknown }).relance) {
        cutVoice.current.set(at, sigs.head);
        setVoices((m) => new Map(m).set(at, parts.head));
      } else if (parts) {
        cutVoice.current.set(at, sigs.head).set(split.tail.id, sigs.tail);
        setVoices((m) => new Map(m).set(at, parts.head).set(split.tail.id, parts.tail));
      }
    };
    const onTemps = (line: Record<string, unknown>) => {
      if (line.type !== "temps" || !STREAM_STEPS) return;
      beats = beats.then(async () => {
        if (annexClosed.current) return;
        const action = filTemps("question", at, line);
        if (!action || action.type !== "temps") return;
        cutVoices(line);
        if (voiceRef.current) await wholeVoice(id, action.step);
        partial = true;
        dispatch(action);
      });
    };
    const body = await postLines(`/api/generation/fil/${id}/intervention/etape/flux`, null, onTemps);
    await beats;
    if (partial && body.type === "step" && voiceRef.current) await wholeVoice(id, body.step);
    if (body.type === "step" && !partial) cutVoices(body);
    if (body.type !== "step") setAnnexWait(null); // no page after all
    dispatch(filAnswer("question", at, body, true));
    return body.type === "step";
  };
  /** S13q: the student closed the annex page: the mini-step being written is cancelled by the
   * API (nothing more is paid); the lesson goes on (the player leaves the page). */
  const annexClosed = useRef(false);
  const closeAnnex = () => {
    annexClosed.current = true;
    setAnnexWait(null);
    void fetch(`/api/generation/fil/${now.current.id}/intervention/etape`, { method: "DELETE" }).catch(() => undefined);
  };
  /** S13v: a click on an action: its cached phrase said at once (before the API answers); the
   * mini-step then waits for it rather than saying a second one. */
  const reacted = useRef<Promise<string> | null>(null);
  const react = (what: BlockAction | "autrement") => {
    reacted.current = relance(actionReaction(what), () => markDelay("actionVoice", "click", "clickToReaction", true));
  };
  const reactedOr = (situation: "autrement" | "tableau") => {
    const said = reacted.current ?? relance(situation);
    reacted.current = null;
    return said;
  };
  /** S13b: « Explique-moi autrement » (button), at the beat being played. */
  const other = async (beat: number | null): Promise<HandReply> => {
    const at = playing.current;
    setAnnexWait("Autrement");
    const out = await post(`/api/generation/fil/${now.current.id}/autrement`, { after: at, beat, events: events.current });
    if (out.type !== "intervention") setAnnexWait(null);
    if (out.type === "plafond") return { text: String(out.message ?? ""), voiceUrl: null };
    if (out.type !== "intervention") return { text: "Je n'ai pas pu préparer ça, on continue.", voiceUrl: null };
    events.current = [...events.current, { step: at, kind: "intervention", text: "Explique-moi autrement.", reply: "" }];
    keep();
    await Promise.all([reactedOr("autrement"), miniNow(at)]);
    return { text: "", voiceUrl: null, forme: "autrement" };
  };
  /** S13b, A1: an action on an element of the board (« Explique-moi ça », « Encore plus simple », « Montre un exemple »). */
  const onBlock = async (block: string, action: BlockAction, beat: number | null, text = ""): Promise<HandReply> => {
    const at = playing.current;
    // R49 (decision of 15/12): « Explique-moi ça » is always shown on the board (a mini-step
    // level with the element), on the speech path too: it was said « au tableau » then only
    // answered orally (the board acts of a block's answer were never carried out)
    // A1: the element clicked is the target of the intervention (its id and its text, data)
    const cible = { id: block, texte: text.slice(0, 400) };
    const out = await post(`/api/generation/fil/${now.current.id}/bloc`, { after: at, block, action, beat, cible, events: events.current });
    if (out.type === "plafond") return { text: String(out.message ?? ""), voiceUrl: null };
    if (out.type !== "intervention") return { text: "Je n'ai pas pu préparer ça, on continue.", voiceUrl: null };
    const said = String(out.dit ?? "");
    events.current = [...events.current, { step: at, kind: "intervention", text: `(${action}) ${block}`, reply: said }];
    keep();
    if (out.forme === "orale") {
      const voice = out.voice as { url?: unknown } | null | undefined;
      return { text: said, voiceUrl: typeof voice?.url === "string" ? voice.url : null, forme: "orale" };
    }
    setAnnexWait(BLOCK_TITLES[action]);
    await Promise.all([reactedOr(actionReaction(action)), miniNow(at)]);
    return { text: "", voiceUrl: null, forme: "tableau" };
  };
  /** S12: the microphone fallback: the recording sent once to the API, never kept. */
  const transcribe = async (audioBlob: Blob): Promise<string> => {
    const form = new FormData();
    form.append("audio", audioBlob, recordingFile(audioBlob.type)); // MIC1: .m4a on iPhone
    const res = await fetch(`/api/generation/fil/${now.current.id}/transcrire`, { method: "POST", body: form });
    const out = (await res.json().catch(() => ({}))) as { text?: unknown };
    if (!res.ok) throw new Error("transcription");
    return String(out.text ?? "");
  };

  // S11h: nothing of the lesson written (no header): the failure is said, even if the greeting
  // (S11g2) is already on the board
  const fail = fil.started && fil.status === "echec" && (!prepared || !fil.header);
  if (!req) return <LiveForm />;
  if (refused) {
    // S13ze: a request refused (S13k): the usual card, with a way back to the form (it was a
    // bare line on a blank page, without any button)
    return (
      <div className="live-form-page" style={{ position: "relative" }}>
        <div className="resume-card live-stop" role="alertdialog" aria-label="Demande refusée" data-testid="live-refused">
          <p className="resume-title">Pas cette leçon</p>
          <p>{refused}</p>
          <div className="resume-actions">
            {/* a full load: this loader keeps the request refused in its state */}
            {/* eslint-disable-next-line @next/next/no-location-assign-relative-destination */}
            <button type="button" className="text-btn primary" data-action="back-to-form" onClick={() => window.location.assign("/lecon/nouvelle")}>Revenir</button>
          </div>
        </div>
      </div>
    );
  }
  if (guard) {
    // B0b: no minutes left (the card « Passer à Major »), no account past the minutes without
    // one, Gribou resting (the daily cap), too many starts; B0f: the database out of reach
    const line = guard === "solde" ? EMPTY : guard === "repos" ? RESTING : guard === "trop" ? TOO_MANY : guard === "base" ? DATABASE_DOWN : "Crée ton compte pour continuer : c'est gratuit.";
    return (
      <div className="live-form-page" style={{ position: "relative" }}>
        <div className="resume-card live-stop" role="alertdialog" aria-label="Leçon pas lancée" data-testid="live-guard" data-guard={guard}>
          <p className="resume-title">{guard === "repos" ? "Gribou se repose" : guard === "solde" ? "Plus de minutes" : guard === "compte" ? "Crée ton compte" : guard === "base" ? "Un instant" : "Doucement"}</p>
          <p>{line}</p>
          <div className="resume-actions">
            {(guard === "solde" || guard === "compte") && (
              <button type="button" className="text-btn primary" data-action="guard-open" onClick={() => setGuardDialog(true)}>{guard === "solde" ? "Voir les offres" : "Créer mon compte"}</button>
            )}
            {/* eslint-disable-next-line @next/next/no-location-assign-relative-destination */}
            <button type="button" className="text-btn" data-action="back-to-form" onClick={() => window.location.assign("/")}>Revenir</button>
          </div>
        </div>
        {guardDialog && guard === "solde" && <MajorDialog onClose={() => setGuardDialog(false)} />}
        {guardDialog && guard === "compte" && <AccountDialog reason="depart" onClose={() => setGuardDialog(false)} />}
      </div>
    );
  }
  if (reread && resumed) return <Reread id={resumed} lesson={reread} />;
  const goneId = error === EXPIRED && typeof window !== "undefined" ? fil.id || resumed || "" : null;
  if (error || fail) {
    return (
      <p className="lesson-loading" role="alert" data-testid="live-error">
        {error || failureText(fil.reason)}
        {error === START_FAILED && (
          <> <button type="button" className="text-btn" data-action="retry-start" onClick={() => window.location.reload()}>Réessayer</button></>
        )}
        {error === EXPIRED && goneId !== null && (
          // a full load: this loader keeps the lesson gone in its state. R20: the board kept in
          // this browser is replayed without any call (« Reprendre ce tableau »)
          goneChoices(goneId, !!loadLesson(window.localStorage, goneId), window.location.href).map((c) => (
            <Fragment key={c.action}> <button type="button" className="text-btn" data-action={c.action} onClick={() => window.location.assign(c.href)}>{c.label}</button></Fragment>
          ))
        )}
      </p>
    );
  }
  // S14d: the same card (same key) before and after the board opens: its state is kept
  const tutorCard = cardOpen && !refused ? <TutorChoice key="tutor-choice" setting={cardSetting} onDone={closeCard} /> : null;
  // G2: Gribou big in the middle and the bar of the real stages, until the programme starts
  // (same key before and after the board opens: it is not drawn again)
  const screen = startScreen({
    resumed: !!resumed,
    blocked: cardOpen || !!choice || !!missing || !!fil.error || !!prepFailed || fil.status === "echec",
    programme: programmeOn,
  });
  const gribouStart = (
    <GribouStart key="gribou-start" shown={screen.shown} gone={screen.gone && !resumed}
      notches={startNotches({
        document: !!req?.lecture, course: req?.mode === "notion" || !!req?.exam, pages: readPages, read: !!source,
        plan: !!fil.header, board: !!prepared?.scenario.steps.some((st) => st.id === PROGRAMME),
        voiceOn, voice: voices.has(PROGRAMME),
      })} />
  );
  if (!prepared || (fil.position && !fil.header)) {
    // C2: a short moment (the fonts, the session): already the paper of the board, never a bare
    // waiting screen; the waiting phrase is written on it with the felt pen. While the card of
    // the tutors is open: the paper and the card, nothing else
    return (
      <>
      <BoardWait text={cardOpen || choice ? "" : fil.position ? `Le tuteur termine d'autres leçons (place ${fil.position})…` : WAIT_TEXT} />
      {tutorCard}
      {gribouStart}
      {/* D1: the choice of the exercise comes before any lesson (no board yet) */}
      {choice && req && !cardOpen && <ChoiceCard exercises={choice} onPick={(i) => startExercise(req, i)} />}
      </>
    );
  }
  const n = prepared.scenario.steps.length;
  // S13zg: the document is still read: the board and « Bonjour » are there. D2: no sign
  // « Je lis ton document… » any more (the 1st notch of the start bar says it, G2)
  const cardSay = missing?.voiceUrl ? { url: missing.voiceUrl, text: missing.message } : null;
  const stopped = (!!fil.error || !!prepFailed) && !finished;
  // S13n: which case stopped it, and its exact reason
  const stopWhy: StopReason | undefined = fil.error
    ? { kind: "echec", reason: fil.error }
    : prepFailed
      ? { kind: "preparation", reason: prepFailed }
      : undefined;
  const lead = openingCount(prepared.scenario.steps); // S11g2: the opening steps
  const done = finished || filDone(fil, n - lead, prepared.rev);
  const filPlayable = finished ? n : lead + playable(fil, n - lead, prepared.rev);
  const said = voiceOn ? voicedSteps(prepared.scenario.steps, voices, sigs) : n;
  return (
    <>
    <LessonScreen name="nouvelle" prepared={prepared} testSpeed={speed} onFont={setFont}
      live={{
        done: done && said >= n, stopped, stopWhy, lessonId: fil.id || undefined, playable: Math.min(filPlayable, said),
        voices: voiceOn ? voices : undefined,
        voicePause,
        voicePauses,
        annexWait,
        closeAnnex,
        voiceStepPause,
        autoStart: !cardOpen, // S14d: held behind the card of the tutors; else it starts by itself
        bare: cardOpen, // C2: until the tutor is chosen, the paper and the card only
        tutorPick,
        // S13zf: no wait phrase while the document is read nor on a card; the card's phrase is
        // said by the lesson's voice player
        holdWait: cardOpen || !!choice || !!missing || (!!req?.lecture && !source),
        cardSay,
        onTutor: (id) => void changeTutor(id),
        onRelance: async (s) => void (await relance(s)),
        onHook: hook,
        onJudge: judge,
        onHand: handUp,
        onHeard: heard,
        onForget: () => early.current?.reset(), // S13y: a cut cancelled: nothing prepared goes on
        onReact: react,
        onOther: other,
        onBlock,
        onTranscribe: transcribe,
        onOrder: orderTold, // R19
        onOrderDone: orderDone,
        onRemoveAnswer: (steps: string[]) => setRemoved((r) => new Set([...r, ...steps])),
        onConfirm: confirmPhrase,
        onSayUrl: sayUrl,
        onGribouAsk: gribouAsk,
        onGribouPrepare: (stepId) => void gribouPrepare(stepId),
        onPreload: preload, // S13i
        onGribouReact: gribouReact,
        onChoiceReact: choiceReact, // R31
        onGribouStop: () => gribouSpeaker.current?.stop(), // S13d: the student answers by voice
        onHush: () => {
          // S13u: the student spoke over the answer: it stops, nothing more of it is said
          handGen.current++;
          // R15 (retour 87, replaces S13w): speaking never closes the page opened for a question,
          // even while it is written: it stays open, its mini-step still comes and plays there;
          // it closes on « Reprendre », the cross, or a request the tutor's decision follows
          audio.current?.pause();
          gribouSpeaker.current?.stop();
        },
        onAway: () => audio.current?.pause(), // S13e: a phrase of the tutor stops too
        onEdits: (ids) => setWiped(ids), // C3: a new board revision
        onPlanBack: planBack, // C3: « annule » after a jump forward
        // X1: the practice exercise at the end of each board (never in the mock exam)
        ...(req?.exam?.rank === MOCK ? {} : { onPractice: practice, onCorrection: correction }), // R48: its correction
        onVoice: (on) => {
          voiceRef.current = on;
          setVoiceOn(on);
        },
        stallMs,
        stallHeld: stallHeld(watch),
        stallBeat: watch.beat,
        resumeKey: fil.id ? `fil-${fil.id}` : undefined,
        onRetry: () => {
          // S13n: the case that stopped it is retried: the layout again, or the step again
          if (prepFailed && !fil.error) {
            setPrepFailed("");
            setPrepTry((t) => t + 1);
            return;
          }
          setPrepFailed("");
          void call(playing.current, true);
        },
        onFinish: () => setFinished(true),
        // A3: the end: the board whole above the band; « Revoir le tableau »; « Terminer » asks first
        overview: ended && !nextShut ? endBand : 0,
        replay,
        confirmEnd: true,
        onEnded: () => {
          setEndMinutes(Math.round((Date.now() - startedAt.current) / 60_000)); // C1: the real time spent
          setEnded(true);
          setNextShut(false); // A3: ended again (after « On continue » or « Revoir le tableau »): the end comes back
          keepBoardState(fil.id, "terminee"); // S14e
          if (req?.exam) void markNotion(req.exam.id, req.exam.rank, "v", fil.id); // E1: seen
        },
        mode: fil.mode,
        // S14f: the statement pinned in the margin (a photo or a file read, not a link or a video)
        statement: source && source.kind !== "video" && source.kind !== "web" && (source.thumbnail || source.name)
          ? { title: source.title, thumbnail: source.thumbnail, text: source.name, pages: source.pages ?? [] } : null,
        onMode: (mode) => {
          dispatch({ type: "mode", mode });
          saveSettings(window.localStorage, { ...loadSettings(window.localStorage), deroule: mode }); // P1: kept for the next lessons
          // during the opening, step 1 asks for its next in the new mode when it starts
          void call(playing.current, true, { mode, soft: true });
        },
        onStepStart: (stepId) => {
          // C4: the first word at the board (the programme or step 1), then the first of step 1
          if (stepId !== ACCUEIL) reportSeen("mot");
          if (stepId === PROGRAMME) {
            // the first time only (a callback keeps its first closure: the state is read here)
            const playedNow = isQuietProgramme(preparedRef.current?.scenario.steps.find((st) => st.id === PROGRAMME));
            setQuietPlan((q) => q ?? playedNow);
          }
          if (stepId !== ACCUEIL) setProgrammeOn(true); // G2: the programme is written: Gribou goes
          if (!OPENING.has(stepId)) reportSeen("etape1");
          if (OPENING.has(stepId)) {
            openingSaid.current.add(stepId); // R15: never said again in another voice
            return; // S11g2: nothing is asked during the opening
          }
          playing.current = stepId;
          shown.current.add(stepId);
          const text = pendingQuestion.current;
          pendingQuestion.current = "";
          if (text) void handUp(text, "").then((r) => (r.voiceUrl ? sayUrl(r.voiceUrl) : undefined));
          // S13i: step 2 asked as soon as step 1 starts (no wait between them); R42: the step
          // after any step, as soon as it starts (written while it plays)
          const ids = now.current.steps.map((st) => st.id).filter((id) => !OPENING.has(id));
          if (askNextAtStart(ids, stepId)) askAhead(stepId);
        },
        // S13e: one step ahead, asked when ≈ 15 s are left in this one (S08k: when it started);
        // R42: already asked at its start, unless NEXT_PUBLIC_FIL_AVANCE_DEBUT=0
        onStepNearEnd: (stepId) => nearStepEnd(stepId),
        onEvent: (ev) => {
          events.current = [...events.current, ev];
          keep();
        },
        // R46 (review V5, point 9): the verdict is final: the step after the question (the
        // reprise of a wrong answer) is asked now, written while the relance is said and the
        // verdict read (2,5 s), not after them
        onVerdict: (stepId, shown) => {
          if (shown) events.current = [...events.current, { step: stepId, kind: "solution" }];
          keep();
          void call(stepId, true);
          atVerdict.current = { step: stepId, shown, seq: latest.current.get(stepId) ?? 0 };
        },
        onDecide: (stepId, shown) => {
          // already asked at the verdict, and no later call about this step since (a question
          // of the student, another decision): nothing is asked twice
          const e = atVerdict.current;
          atVerdict.current = null;
          const asked = askedAtVerdict(e, stepId, shown, latest.current.get(stepId));
          const told = !!e && e.step === stepId && e.shown; // its « solution » event is there
          if (shown && !told) events.current = [...events.current, { step: stepId, kind: "solution" }];
          keep();
          dispatch({ type: "decided", step: stepId, shown });
          if (!asked) void call(stepId, true);
        },
        onAsk: (text) => {
          // S11h: a question asked during the opening waits for step 1 (it was lost); S13b:
          // otherwise « J'ai une question » goes the way of any intervention (onHand)
          if (!playing.current) pendingQuestion.current = text;
          else ask(playing.current, text);
        },
      }} />
    {tutorCard}
    {gribouStart}
    {choice && req && <ChoiceCard exercises={choice} onPick={(i) => startExercise(req, i)} />}
    {missing && req?.lecture && <FigureCard missing={missing} lecture={req.lecture} onGo={(figure) => startExercise(req, missing.exercice, figure)} />}
    {ended && !nextShut && (
      <EndScreen lesson={fil.id ?? ""} title={prepared.scenario.header.title} minutes={endMinutes} next={req?.lecture ? source?.next : undefined} total={source?.exercises ?? 0}
        exam={req?.exam ? req.exam.id : undefined}
        notions={req?.lecture && !req.exam ? otherNotions(source?.notions ?? [], [req.statement, ...fil.titles, prepared.scenario.header.title]) : []} onNotion={(n) => req && window.location.assign(notionUrl(req, n, window.location.search))}
        onNext={() => req && source?.next && startExercise(req, source.next.index)}
        onClose={() => setNextShut(true)}
        // A3: the tutor goes further (a step asked after the last one, played as it comes)
        onContinue={() => {
          setNextShut(true);
          const last = fil.steps.at(-1)?.id;
          if (last) ask(playing.current || last, CONTINUE_ASK);
        }}
        // A3: played again from the start, from what is there (no call)
        onReplay={() => {
          setNextShut(true);
          setReplay((r) => r + 1);
        }}
        onHeight={setEndBand}
        report={{ lesson: fil.id ?? "", board: prepared.scenario.header.title, step: fil.steps.at(-1)?.id ?? "" }}
        offer={offer} onOffer={(yes) => {
          offerVoice.current?.stop();
          setOffer("");
          if (!yes) return;
          setNextShut(true); // the board is shown while Gribou walks
          startVisite();
        }} />
    )}
    {source && (source.thumbnail || source.name || source.url) && <SourceCard source={source} />}
    {req?.exam && <ExamReturn lesson={req.exam} session={fil.id} done={ended} />}
    </>
  );
}

/** S09: the lesson of the exercise `index` of the document (a new start; the reading is kept by
 * the API, nothing is read nor paid again). */
const urlOf = (v: unknown): string | null => {
  const url = v && typeof v === "object" ? (v as { url?: unknown }).url : null;
  return typeof url === "string" ? url : null;
};

/** C2: the board actions of the register (checked by the API), the sentence of one impossible. */
function boardActs(out: Record<string, unknown>): Pick<HandReply, "stepBack" | "acts" | "impossible" | "jump"> {
  const acts = readActs(out.actions_tableau);
  const no = typeof out.impossible === "string" ? out.impossible.trim().slice(0, 200) : "";
  const jump = readJump(out.plan); // C3: « annule » brings back where we were
  return {
    ...(jump ? { jump } : {}),
    ...(typeof out.revenir === "string" && out.revenir ? { stepBack: out.revenir } : {}),
    ...(acts.length ? { acts } : {}),
    ...(no ? { impossible: { text: no, voiceUrl: urlOf(out.impossible_voice) } } : {}),
  };
}

/** R10 (feedback 68): the board of another notion of the page « Mon examen » opened (this one
 * stays « En cours » with its lesson). B3: `index` is its place among the notions sent with
 * this lesson: found in the course by its name. */
async function openExamNotion(lesson: ExamLesson, index: number, session: string): Promise<void> {
  const page = await loadExam(lesson.id).catch(() => null);
  const name = lesson.notions[index];
  const target = page && name ? notionsOf(page).find((n) => n.title === name) : undefined;
  if (!page || !target) return window.location.assign(examHref(lesson.id));
  if (session) await markNotion(lesson.id, lesson.rank, "e", session).catch(() => null);
  window.location.assign(boardUrl(page, target.id));
}

function startExercise(req: LiveRequest, index: number, figure?: "sans" | "ajoutee"): void {
  // a full load: this loader holds the stopped start in its state
  // S13k2: `figure` is the choice for this exercise only; S13zg: `?dev=1` is kept
  window.location.assign(exerciseUrl(req, index, figure, window.location.search));
}

/** S13k2: the statement refers to a figure that is not in the document. The tutor says it, then
 * waits: the figure is sent (read alone, then the lesson is written with it) or the lesson goes
 * on without it (a classic case of the course, said clearly). Nothing is written before.
 * S13zf: its phrase is said by the lesson's voice player (`cardSay`), not by the card. */
function FigureCard({ missing, lecture, onGo }: { missing: MissingFigure; lecture: string; onGo: (figure: "sans" | "ajoutee") => void }) {
  const input = useRef<HTMLInputElement | null>(null);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState("");
  const send = async (file: File | undefined) => {
    if (!file || sending) return;
    setSending(true);
    setFailed("");
    const out = await uploadFigure(lecture, missing.exercice, file);
    if ("error" in out) {
      setFailed(out.error);
      setSending(false);
      return;
    }
    onGo("ajoutee");
  };
  return (
    <div className="source-choice" role="dialog" aria-modal="true" aria-labelledby="figure-missing-title" data-testid="figure-missing">
      <form onSubmit={(e) => e.preventDefault()}>
        <h2 id="figure-missing-title">Il me manque une figure</h2>
        <p data-testid="figure-missing-message">{missing.message}</p>
        <input ref={input} type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif,application/pdf,.pdf" hidden data-testid="figure-file" onChange={(e) => void send(e.target.files?.[0])} />
        {failed && <p className="note" role="alert" data-testid="figure-error">{failed}</p>}
        <div className="next-exercise-actions">
          <button type="button" className="live-go" data-action="add-figure" disabled={sending} onClick={() => input.current?.click()}>{sending ? "Je regarde ta figure…" : "Ajouter la figure"}</button>
          <button type="button" className="text-btn" data-action="without-figure" disabled={sending} onClick={() => onGo("sans")}>Continuer sans</button>
        </div>
        <p className="source-hint">Sans la figure, je prends un cas type du cours et je te le dis.</p>
      </form>
    </div>
  );
}

/** S09: several exercises found in the document: the student picks the one of this lesson. */
function ChoiceCard({ exercises, onPick }: { exercises: FoundExercise[]; onPick: (index: number) => void }) {
  const [picked, setPicked] = useState(0);
  return (
    <div className="source-choice" role="dialog" aria-modal="true" aria-labelledby="source-choice-title" data-testid="exercise-choice">
      <form onSubmit={(e) => { e.preventDefault(); onPick(picked); }}>
        <h2 id="source-choice-title">J&apos;ai trouvé {exercises.length} exercices. Lequel on fait ?</h2>
        <ul>
          {exercises.map((ex) => (
            <li key={ex.index}>
              <label className={picked === ex.index ? "on" : ""}>
                <input type="radio" name="exercice" value={ex.index} checked={picked === ex.index} onChange={() => setPicked(ex.index)} />
                <strong>{ex.title}</strong>
                <span>{ex.start.length >= 180 ? `${ex.start}…` : ex.start}</span>
              </label>
            </li>
          ))}
        </ul>
        <p className="source-hint">Une leçon par exercice : tu pourras faire les autres ensuite.</p>
        <button type="submit" className="live-go" data-action="pick-exercise">Commencer</button>
      </form>
    </div>
  );
}

/** E1: back to the page « Mon examen » of this board. V1 (DECISIONS 10/12 17 h 50): the notion
 * is « Vue » only when its board is finished (played to its end), else « En cours ». */
async function backToExam(lesson: ExamLesson, session: string | undefined, done = false): Promise<void> {
  await markNotion(lesson.id, lesson.rank, done ? "v" : "e", session ?? "");
  window.location.assign(examHref(lesson.id));
}

function ExamReturn({ lesson, session, done = false }: { lesson: ExamLesson; session?: string; done?: boolean }) {
  return (
    <button type="button" className="exam-return" data-action="exam-return" onClick={() => void backToExam(lesson, session, done)}>
      ← Mon cours
    </button>
  );
}

/** S09: the thumbnail of the photo / PDF, folded, to compare with what the tutor wrote.
 * S10: a document without thumbnail (Word, slides, text, web page, video): its name and link. */
function SourceCard({ source }: { source: LessonSource }) {
  const [open, setOpen] = useState(false);
  const video = source.kind === "video";
  return (
    <div className={`source-card${open ? " open" : ""}`} data-testid="source-card">
      <button type="button" className="source-toggle" data-action="source-toggle" aria-expanded={open} onClick={() => setOpen((o) => !o)}
        title={open ? "Replier ton document" : "Voir ton document"}>
        {video ? "🎬" : "📄"} {open ? "Replier" : video ? "Ta vidéo" : "Ton document"}
      </button>
      {open && source.thumbnail && (
        // eslint-disable-next-line @next/next/no-img-element -- a private thumbnail served by the API
        <img src={source.thumbnail} alt={`Ton document : ${source.title}`} />
      )}
      {open && source.note && <p className="source-hint" data-testid="source-note">{source.note}</p>}
      {open && !source.thumbnail && (
        <div className="source-doc" data-testid="source-doc">
          <p className="source-name">{source.name || source.title}</p>
          {source.url && /^https?:/.test(source.url) && (
            <a href={source.url} target="_blank" rel="noopener noreferrer nofollow">{video ? "Revoir la vidéo" : "Ouvrir la page"}</a>
          )}
          {video && !!source.minutes && <p className="source-hint">Cette vidéo a compté {source.minutes} min de ton temps.</p>}
        </div>
      )}
    </div>
  );
}

const MODES: { value: LiveRequest["mode"]; label: string }[] = [
  { value: "exercise", label: "Mon exercice" },
  { value: "notion", label: "Une notion" },
  { value: "exam", label: "Mon cours" },
];

/** S08j: the small form of /lecon/nouvelle without parameters (the real home page comes later). */
function LiveForm() {
  const router = useRouter();
  const [req, setReq] = useState<LiveRequest>({ statement: "", mode: "exercise", level: "", stops: "guide", deroule: "interactif" });
  const set = <K extends keyof LiveRequest>(k: K, v: LiveRequest[K]) => setReq((r) => ({ ...r, [k]: v }));
  const [tutorId, setTutorId] = useState(() => (typeof window === "undefined" ? "" : loadSettings(window.localStorage).tutor));
  const [name, setName] = useState(() => (typeof window === "undefined" ? "" : loadSettings(window.localStorage).name));
  const keepName = (value: string) => {
    setName(value);
    // S13i: checked on what was typed (« h1tler » cleaned would become « htler »)
    saveSettings(window.localStorage, { ...loadSettings(window.localStorage), name: checkName(value).refused ? "" : cleanName(value) });
  };
  const pickTutor = (id: string) => {
    setTutorId(id);
    saveSettings(window.localStorage, { ...loadSettings(window.localStorage), tutor: id });
  };
  // S09: a photo or PDF instead of a typed statement (read by the API while the lesson opens)
  const [file, setFile] = useState<File | null>(null);
  const [pages, setPages] = useState("");
  const [askPages, setAskPages] = useState(false);
  const [fileError, setFileError] = useState("");
  const [sending, setSending] = useState(false);
  const [dragging, setDragging] = useState(false);
  const takeFile = (f: File | null | undefined) => {
    if (f) setLink(""); // S10: a file or a link, not both
    setFile(f ?? null);
    setFileError("");
    setAskPages(false);
    setPages("");
  };
  // S10: a link, its extract, and the text pasted when it fails; S10b: any link, recognised by
  // the server (page, document, YouTube, video or audio file)
  const [link, setLink] = useState("");
  const [video, setVideo] = useState<LinkInfo | null>(null);
  const [extract, setExtract] = useState({ debut: "", fin: "" });
  const [paste, setPaste] = useState("");
  const [askPaste, setAskPaste] = useState(false);
  const kind = linkKind(link);
  useEffect(() => {
    if (!kind) return;
    let gone = false;
    const timer = window.setTimeout(async () => {
      const out = await linkInfo(link);
      if (gone) return;
      if ("error" in out) {
        setFileError(out.error);
        setAskPaste(true);
      } else {
        setVideo(out);
      }
    }, 400);
    return () => { gone = true; window.clearTimeout(timer); };
  }, [link, kind]);
  const takeLink = (value: string) => {
    setLink(value);
    setVideo(null);
    setFileError("");
    setAskPaste(false);
    if (value.trim()) {
      setFile(null);
      setAskPages(false);
    }
  };
  const extractNeeded = !!video?.needs_extract && !(extract.debut.trim() && extract.fin.trim());
  const ready = !!file || !!req.statement.trim() || (askPaste && !!paste.trim()) || (!!kind && !extractNeeded);
  return (
    <main className="live-form-page">
      <form className="live-form" data-testid="live-form" onSubmit={async (e) => {
        e.preventDefault();
        if (!ready || sending) return;
        markDelay("click"); // S13m: the start measured from here (?dev=1)
        const pasted = askPaste && !!paste.trim();
        if (!file && !kind && !pasted) {
          router.push(`/lecon/nouvelle?${liveQuery(req)}${devTail()}`);
          return;
        }
        setSending(true);
        const out = file ? await uploadFile(file, pages) : pasted ? await sendText(paste) : await sendLink(link, extract);
        setSending(false);
        if ("error" in out) {
          setFileError(out.error);
          if (out.code === "pages_max" || out.code === "taille" || out.code === "pages") setAskPages(true);
          if (!file && !pasted && out.code !== "duree_max") setAskPaste(true); // S10: « colle le texte »
          return;
        }
        router.push(`/lecon/nouvelle?${liveQuery({ ...req, lecture: out.id })}${devTail()}`);
      }}>
        <h1>Nouvelle leçon</h1>
        <fieldset className="live-modes">
          <legend>Mode</legend>
          {MODES.map((m) => (
            <label key={m.value} className={req.mode === m.value ? "on" : ""}>
              <input type="radio" name="mode" value={m.value} checked={req.mode === m.value} onChange={() => set("mode", m.value)} />
              {m.label}
            </label>
          ))}
        </fieldset>
        <label className="live-field">
          {req.mode === "notion" ? "La notion à expliquer" : "L'énoncé"}
          <textarea name="enonce" rows={7} required={!file && !kind && !askPaste} maxLength={20000} value={req.statement}
            placeholder={req.mode === "notion" ? "Par exemple : la dérivée d'une fonction composée" : "Colle ou écris ton exercice ici"}
            onChange={(e) => set("statement", e.target.value)} />
        </label>
        {req.mode !== "exam" && (
          <div className={`live-file${dragging ? " dragging" : ""}`} data-testid="file-drop"
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => { e.preventDefault(); setDragging(false); takeFile(e.dataTransfer.files?.[0]); }}>
            <span className="live-file-or">ou envoie un fichier : photo, PDF, Word, diapositives, texte (glisse-le ici)</span>
            <div className="live-file-buttons">
              <label className="text-btn">
                Fichier
                <input type="file" name="fichier" accept={FILE_ACCEPT} data-action="file-pick" hidden onChange={(e) => takeFile(e.target.files?.[0])} />
              </label>
              <label className="text-btn live-camera">
                Prendre une photo
                <input type="file" name="photo" accept="image/*" capture="environment" data-action="file-camera" hidden onChange={(e) => takeFile(e.target.files?.[0])} />
              </label>
            </div>
            {file && (
              <p className="live-file-name" data-testid="file-name">
                {file.name || "Document"} <button type="button" className="text-btn" data-action="file-clear" onClick={() => takeFile(null)}>Retirer</button>
              </p>
            )}
            {askPages && (
              <label className="live-field small">
                {req.mode === "notion" ? "Pages du cours" : "Pages de ton exercice"} <span>(par exemple 5-8)</span>
                <input name="pages" data-testid="file-pages" maxLength={60} value={pages} onChange={(e) => setPages(e.target.value)} />
              </label>
            )}
            <label className="live-field small live-link">
              Lien <span>(page web, document, vidéo ou YouTube)</span>
              <input name="lien" type="url" inputMode="url" data-testid="link" maxLength={2000} placeholder="https://…"
                value={link} onChange={(e) => takeLink(e.target.value)} />
            </label>
            {link.trim() && !kind && <p className="source-hint">Colle un lien complet, qui commence par https://</p>}
            {video && (
              <div className="live-video" data-testid="link-info" data-kind={video.kind ?? "youtube"}>
                <p>{linkLabel(video)}{video.duration_s !== null && <span> ({clockText(video.duration_s)})</span>}</p>
                {(video.needs_extract || videoCountText(video)) && (
                  <p data-testid="video-count">
                    {video.needs_extract ? "Cette vidéo est longue : choisis un extrait de 60 minutes au plus." : videoCountText(video)}
                  </p>
                )}
                {video.needs_extract && (
                  <div className="live-extract">
                    <label>Début <input name="debut" data-testid="video-start" placeholder="12:00" maxLength={10} value={extract.debut}
                      onChange={(e) => setExtract((x) => ({ ...x, debut: e.target.value }))} /></label>
                    <label>Fin <input name="fin" data-testid="video-end" placeholder="1:02:00" maxLength={10} value={extract.fin}
                      onChange={(e) => setExtract((x) => ({ ...x, fin: e.target.value }))} /></label>
                  </div>
                )}
              </div>
            )}
            {fileError && <p className="live-file-error" role="alert" data-testid="file-error">{fileError}</p>}
            {askPaste && (
              <label className="live-field">
                {kind === "video" || (video && isVideo(video)) ? "La transcription de la vidéo" : "Le texte de la page"}
                <textarea name="texte" rows={6} data-testid="paste-text" maxLength={42000} value={paste} onChange={(e) => setPaste(e.target.value)} />
              </label>
            )}
          </div>
        )}
        <fieldset className="live-modes">
          <legend>Déroulé</legend>
          <label className={req.deroule === "interactif" ? "on" : ""}>
            <input type="radio" name="deroule" value="interactif" checked={req.deroule === "interactif"} onChange={() => set("deroule", "interactif")} />
            Je participe <span>(le tuteur s&apos;arrête pour me poser des questions)</span>
          </label>
          <label className={req.deroule === "expose" ? "on" : ""}>
            <input type="radio" name="deroule" value="expose" checked={req.deroule === "expose"} onChange={() => set("deroule", "expose")} />
            J&apos;écoute <span>(sans arrêt : je lève la main quand je veux)</span>
          </label>
        </fieldset>
        <label className="live-field small">
          Ton prénom <span>(facultatif)</span>
          <input name="prenom" data-setting="name" maxLength={NAME_MAX} autoComplete="given-name" value={name} onChange={(e) => keepName(e.target.value)} />
        </label>
        {name.trim() && checkName(name).refused && <p className="note" role="status" data-testid="name-refused">{NAME_REFUSED}</p>}
        <TutorCards value={tutorId} onChange={pickTutor} />
        <button type="submit" className="live-go" data-action="live-start" disabled={!ready || sending}>{sending ? "Envoi…" : "Lancer la leçon"}</button>
      </form>
    </main>
  );
}

/** D1: the strings of a list field of an event ([] when absent or malformed). */
function strings(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
}
