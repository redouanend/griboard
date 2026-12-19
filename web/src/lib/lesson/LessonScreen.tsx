"use client";
// The lesson screen (S06): the board fills the page (16:9 kept), with a thin top bar, the
// control bar, the karaoke subtitle, the answer bar and its history, the stack of previous
// boards, the felt-pen noise, the settings panel and the "Tourne ton téléphone" screen.
// S11h: a notebook (cahier) fills the whole window, edge to edge: no bars, the controls float
// over the paper in pills (data-layout="plein"); the lessons in pages keep their 16:9 frame.
import { holdOnlyAsked, pauseCardShown } from "./pause";
import { actionRequest, faster, slower } from "./chat";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useReducer, useRef, useState, type CSSProperties, type ReactElement } from "react";

import { Board, type BlockActionName, type Theme } from "@/lib/board/Board";
import {
  boardHeight, boardWidth, cameraAt, cameraShots, figureGlides, figureMoves, inAnnex, placeOf, screenEdges, screenView, settleTimes, tuckedUnderTop, useCamera, VIEW_H, VIEW_W, zoomOf, type Insets,
} from "@/lib/board/camera";
import { endsOnQuestion, mainViewAt, overviewBox, pageOfSteps, ZONE_CHECK, zoomStepped } from "@/lib/lesson/annex";
import { annexJump, miniRank, newestMini } from "@/lib/lesson/annex-hold";
import { afterDetour, detourFrom, type Detour } from "@/lib/lesson/detour";
import { BOARD_BG, DEFAULT_FONT, FONTS } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { SPEEDS, speedLabel } from "@/lib/board/speeds";
import { stateAt, type BoardState } from "@/lib/board/state";
import { buildLesson, READING_CPS } from "@/lib/board/timing";
import { usePlayer, type Perf, type PlayerControl } from "@/lib/board/usePlayer";
import type { Scenario } from "@/lib/scenario/types";

import { answerMark, expectedAnswer, type AnswerMark } from "./answer";
import { capChange } from "@/lib/board/gestures";
import { FeltSound, feltGain, penActive, penColor, penStroke } from "./felt";
import { askNextNow, leftInStep } from "./ahead";
import { onAway, onVisibility, pageHidden } from "./away";
import { Ear, heldBoard, micAllowed } from "./ear";
import { OPENING, openingCount, unsaidOpening } from "./opening";
import { offProgramme } from "./titres";
import { keyAction, panKey } from "./keys";
import { usePanGestures } from "./pan";
import { LessonTimer } from "@/components/temps/LessonTimer";
import { STUDENT_ACTION } from "@/lib/temps/temps";
import { ReportPanel } from "@/components/signalement/ReportPanel";
import { RemarkButton } from "@/components/remarques/RemarkButton";
import { FinishConfirm } from "@/components/fin/FinishConfirm";
import { useEndOverview } from "@/lib/fin/overview";
import { TimePill } from "@/components/offers/TimePill";
import { portraitUrl } from "./tutor-choice";
import { blocksAt, ownBoxes, phoneView, stepTexts } from "@/lib/board/cadrage";
import { useKeyboardInset } from "./keyboard";
import { cleanName, DEFAULT_SETTINGS, HAND_FONTS, loadSettings, NAME_MAX, saveSettings, WRITINGS, writingOf, type Settings, type Writing } from "./settings";
import { useBoardWriting } from "./writing";
import { BoardDownload } from "@/components/export/BoardDownload";
import { setBoardSource } from "@/lib/export/source";
import { clearResume, loadResume, loadResumeAtStep, planStates, saveResume, type Delay, type Saved } from "./cahier";
import type { FilEvent, FilMode } from "./fil";
import { boardOfSegments, initialStack, lastSegmentOfBoard, stackBoards, stackReducer } from "./stack";
import { Subtitle, subtitlePx } from "./Subtitle";
import { afterHand, awaitsAfterCheck, holdsAfterCheck, NO_TRIES, planVerdict, runAfterAnswer, runVerdict, type Answered, type Judged, type Reaction, type Tries, type VerdictPlan } from "./answer-flow";
import { floor } from "./floor";
import { BRIDGE, BRIDGE_PAUSE_MS, bridgeLine, bridgeTarget, bridgeTitle, fadedCss, fadedElements } from "./reprise";
import { MODE_HINTS, MODE_NAMES } from "./modes";
import { Notation, plainNotation } from "./notation";
import { HAND_SENDS, quickButtons } from "./quick";
import { ASK_AGAIN_MS, askAgain, HAND_TAIL_MS, atQuestion, keepsWritten, type GribouAsked, type GribouTurn } from "./gribou-turn";
import { inTime, resumeAnswer, RESUME_QUESTION, type ResumeChoice } from "./resume-ask";
import { readEndTuning, speechEnd } from "./endpoint";
import { oralBoard, oralTimes } from "./oral";
import { revisitNote } from "./revisit";
import { currentMe, saveFirstName } from "@/lib/compte/account";
import { gribouAsks, gribouByLevel, gribouCue, mayAskNow, tutorAsked, gribouDelays, markDelay, moodOf, withGribou, type GribouLine, type Mood } from "./gribou";
import { useGribouVisit } from "./gribou-place";
import { GRIBOU_LEVELS, isBig, useGribouActs, type GribouLevel } from "./gribou-anim";
import { gribouSize, thinksNow } from "./gribou-size";
import { shortAnswer, spoken as spokenLog, studentFilter } from "./spoken";
import { downloadRecording, startMicRecording, type MicRecorder } from "./micRecord";
import { RECORD_MS } from "./micReplay";
import { CutFlow } from "./cutflow";
import { checkName, NAME_REFUSED } from "./names";
import { GribouFigure } from "./GribouFigure";
import { barRoom } from "./bar-room";
import { GribouSubtitle } from "./GribouSubtitle";
import { MicPrivacy } from "./mic-privacy";
import { listen, micKind, type Listening } from "./speech";
import { blockBarOn, elementText } from "./blocks";
import { cutsTutor, meaningful, FADE_MS, HALF_VOLUME, isEcho, LISTEN_SENTENCE, SPEECH_END_MS, speechEndMs, startVoiceWatch, stopPoint, type MicReading, type StopPlan, type VoiceWatch } from "./interrupt";
import { wordTimingsOf } from "./words";
import { useVoiceClock } from "./useVoiceAudio";
import { fetchTutors, TutorCards, useTutors } from "./TutorCards";
import { CHECK_MAX_MS, CHECK_MS, NOTICE_MS, settingNotice } from "./intervene";
import { END_QUESTION, END_SILENCE_MS, PRACTICE_QUESTION, PRACTICE_QUICK, SEARCH_QUICK, SEARCH_WAIT_MS, SOLO_TITLE, WHICH_WAIT_MS, correctionRequest, endAnswer, practiceReply, practiceRequest, questionCount, questionNumber } from "./fin";
import { chosenTutor, situationOf, type Situation } from "./tutors";
import { closingBeats, PASSAGE, planAhead, planBeforeEnd, programmeCard, programmeView, TICK, TRANSITION_TAIL, waitsOnPlan, withTransitions } from "./transitions";
import { isPiece, planPlace } from "./sync";
import { watchFreeze } from "./freeze";
import { FluidityMeter, postFluidity } from "./fluidite";
import { Pins } from "./Pins";
import { drawnBoxes, marginFree, PIN_MIN_WIDTH, pinStrip, questionPin, shownPins, wordPins, type PinStatement } from "./pin-list";
import { editedBoard, inksOf, keptOnBack, NO_EDITS, NO_HISTORY, run as runActs, sizedView, withNav, withUi, type BoardAct, type Edits, type History, type Move, type UiSet } from "./actions";
import { completeOrder, CONFIRM, CONFIRM_TEXT, FULLSCREEN_BLINK_MS, FULLSCREEN_CLICK, fullscreenNeedsClick, heardFor, matchOrder, needsApi, orderClock, orderOpen, redrawTarget, schemaId, UNDO_WINDOW_MS, type Order } from "./orders";
import { boardItems, pointedBlocks, pointTimes, spokenMs, type BoardItem } from "./pointing";
import { presentedNow, type Presented } from "./presented";
import { delayText, reportStop, stopLine, type StopReason } from "./stop";
import type { Pauses, VoiceMap } from "./voice";
import { Visite } from "@/lib/visite/Visite";
import { onOpen as onVisiteOpen, onRunning as onVisiteRunning, startVisite } from "@/lib/visite/visite-steps";

// S08l, R8: how long a lesson « au fil » may wait at the missing part before the stop card
import { LIVE_STALL_MS } from "./startWatch";
import { JUMP_BACK_LABEL, jumpFrom, jumpLeft, jumpOffered, type JumpBack } from "./jump-back";
import { carryOnBack, NO_CARRIED, stepsFrom, withCarried, zoneElements, type Carried } from "./retour";
import { TRANSITION, transitionDelays, WaitPhrases } from "./transition";
import { continuousListening } from "../micro/ios";
export { LIVE_STALL_MS };
// S13s: at the start (the plan or step 1 late), after ≈ 1 s of silence, ONE sentence at most:
// the hook on the subject, or a generic waiting sentence when it is late; then silence with a
// discreet sign (« visualizing »), never a 2nd sentence (S13p said up to 3, Redouane: worse)
export const WAIT_PHRASE_FIRST_MS = 900;

export interface LessonScreenProps {
  /** SN4: the key of a position kept by the same lesson played « au fil » (read again). */
  resumeFrom?: string;
  name: string; // example name (URL)
  prepared: Prepared & { scenario: Scenario };
  /** S08n: the student picked another board font: the notebook is laid out again with it. */
  onFont?: (key: string) => void;
  testSpeed?: number; // ?vitesse= (tests only, not saved)
  showFps?: boolean; // ?fps=1
  delay?: Delay | null; // ?retard=… (tests): a beat or a figure generated late
  /** Live generation (S08h, /lecon/nouvelle): the scenario holds the steps received so far;
   * `done` once the last one is there (the lesson then ends after it). S08j: `stopped`, the
   * lesson stopped before its end: a card offers « Réessayer la suite » / « Terminer la leçon »
   * when the student reaches the missing part. */
  live?: LiveHooks;
}

/** S08k2, lesson « au fil »: what the player tells the loader (which asks the API). */
export interface LiveHooks {
  done: boolean;
  stopped?: boolean;
  stopWhy?: StopReason; // S13n: which case stopped it, and its exact reason
  lessonId?: string; // S13n: the session, for the API log
  stallMs?: number; // S08l: waiting on « Visualisation… » longer than this shows the stop card
  // R8 (point 55): at the start, no delay before the generation starts (reading, choice), and
  // the delay starts again at each event of the server (`stallBeat` changes)
  stallHeld?: boolean;
  stallBeat?: number;
  /** S11g: the lesson « au fil » is kept for a page loaded again under this name (its session). */
  resumeKey?: string;
  onRetry?: () => void;
  onFinish?: () => void;
  onEnded?: () => void; // S13k: the lesson was played to its end
  overview?: number; // A3: the end band's height: the notebook zooms out whole above it (0: no)
  replay?: number; // A3: « Revoir le tableau »: each new value plays it again from the start
  confirmEnd?: boolean; // A3: « Terminer » asks first (« Tu auras un récap et un quiz »)
  playable?: number; // steps the player may play (the next ones are being written or prepared)
  mode?: FilMode; // « Je participe » / « J'écoute », changeable in the top bar
  statement?: PinStatement | null; // S14f: the statement pinned in the right margin (photo, PDF)
  onMode?: (mode: FilMode) => void;
  onStepStart?: (stepId: string) => void; // a step starts playing
  onStepNearEnd?: (stepId: string) => void; // S13e: ≈ 15 s left in the step: the next one is asked
  onEvent?: (ev: FilEvent) => void; // an answer, a hint, « Je ne sais pas »
  onDecide?: (stepId: string, shown: boolean) => void; // the question is over (solution or not)
  // R46: the verdict is final (the lesson leaves the question after the relance and the pause):
  // what follows may be asked now; `onDecide` still comes when the lesson goes on
  onVerdict?: (stepId: string, shown: boolean) => void;
  onAsk?: (text: string) => void; // « J'ai une question »: a mini-step
  /** S11c: the voice of the steps said so far, and the pause after a said beat (s). */
  voices?: VoiceMap;
  voicePause?: number;
  voicePauses?: Pauses; // SN1: pauses by the meaning of the beat
  voiceStepPause?: number; // S11f: pause after the last beat of a step (s)
  onVoice?: (on: boolean) => void; // the « Voix » setting (read at load, then each change)
  /** The lesson starts by itself; `false` holds it (the card of the tutors is open). */
  autoStart?: boolean;
  /** C2: the card of the tutors is open: only the paper shows (no board content, no pill, no
   * bottom bar, no subtitle, no Gribou). */
  bare?: boolean;
  onTutor?: (id: string) => void; // the tutor setting (read at load, then each change)
  tutorPick?: string; // S14d: the tutor chosen on the card before the lesson: the setting follows
  /** A moment for a short phrase of the tutor; resolves once it was said (S11e: one voice at a
   * time, the lesson goes on after it). */
  onRelance?: (situation: Situation) => Promise<void> | void;
  /** S13s: the hook on the subject, said if it is ready in time; false: not said. */
  onHook?: () => Promise<boolean> | boolean;
  /** S13zf: no wait phrase now: the document is still read, or the start stopped on a card
   * (missing figure, choice of the exercise). */
  holdWait?: boolean;
  /** S13zf: the phrase of the card the start stopped on, said by the lesson's voice player
   * (`onSayUrl`: one voice at a time) once « Bonjour … ! » is over. */
  cardSay?: { url: string; text: string } | null;
  /** S12: an answer judged by the API (the code, then the exchange model). */
  onJudge?: (stepId: string, text: string, attempt: number, gribou?: boolean, wrong?: number) => Promise<Judged>; // S13h: Gribou asked; SN4: wrong answers so far
  /** S12: a raised hand: a short spoken answer (its text and sound), then the lesson goes on.
   * S13: any intervention (`sentence`: the one being said): oral, board (a mini-step after the
   * step) or refocus. */
  onHand?: (text: string, sentence: string, beat?: number | null, board?: BoardItem[], shown?: Presented, live?: HandLive) => Promise<HandReply>; // S13v: board; I1: what was really presented; V3: `live`
  /** S13v: the student's provisional words (an intervention prepared before the end of speech). */
  onReact?: (what: BlockAction | "autrement") => void; // S13v: a click on an action: said at once
  onHeard?: (text: string, sentence: string, beat: number | null, board: BoardItem[], shown?: Presented) => void;
  /** S13b: « Explique-moi autrement » at the beat `beat` of the step being played: resolves
   * once the mini-step « Autrement » is there (played at once). */
  onOther?: (beat: number | null) => Promise<HandReply>;
  /** S13b: an action on a block of the notebook (its element id). */
  onBlock?: (block: string, action: BlockAction, beat: number | null, text?: string, live?: HandLive) => Promise<HandReply>; // A1: `text`: the element's
  links?: Readonly<Record<string, string>>; // S13b: first element of a mini-step → its block
  annexWait?: { title: string; n: number } | null; // S13m: an annex page opened while it is written
  closeAnnex?: () => void; // S13q: the student closed the annex page: its mini-step is cancelled
  onTranscribe?: (audio: Blob) => Promise<string>; // S12: the microphone fallback
  /** R19: a direct order told to the API (no model): its answer (the step to go back to, the
   * plan cut, or `modele`: the tutor's decision is asked instead). */
  onOrder?: (text: string, beat: number | null, delai: number | null, undone: boolean) => Promise<OrderAnswer>;
  onOrderDone?: (text: string, said: string) => void; // R19: the order joins the events
  onRemoveAnswer?: (steps: string[]) => void; // R27: an answer zone taken away (out of the copy kept)
  onConfirm?: (situation: Situation) => Promise<{ text: string; url: string | null } | null>; // R19: its cached phrase
  onSayUrl?: (url: string, text?: string) => Promise<void> | void; // S12: a sentence of the model, said
  /** S12b: Gribou says an opening phrase then the question of `stepId` (its own voice);
   * `show` puts its line in the subtitle (null: done). Resolves once said (or failed). */
  onGribouAsk?: (stepId: string, show: (line: GribouLine | null) => void, turn?: GribouTurn) => Promise<GribouAsked | void>;
  /** S13h: Gribou's short reaction to a verdict (cached), before the tutor says the rest. */
  onGribouReact?: (verdict: Reaction, show: (line: GribouLine | null) => void) => Promise<void>;
  /** R31: the tutor's short reaction to a clicked choice (`bonne`, `erreur`), at once from the
   * cache; `show` puts its text under the board (shown even without a sound). */
  onChoiceReact?: (situation: Situation, show: (line: GribouLine | null) => void) => Promise<void>;
  /** S13h: a step with an « À toi » box arrived: Gribou's question is made now (≈ 5 s). */
  onGribouPrepare?: (stepId: string) => void;
  onPreload?: (what: { url?: string; situation?: Situation }) => void; // S13i: ready while Gribou reacts
  onGribouStop?: () => void; // S13d: the student speaks: Gribou stops at once
  onForget?: () => void; // S13y: the intervention is over or cancelled: an answer still prepared is dropped
  onHush?: () => void; // S13u: the student spoke over an answer: what it still had to say is dropped
  onAway?: () => void; // S13e: the student left the lesson (tab hidden, page left): phrases stop
  /** C3: what the student erased changed (the board revision): a step prepared that relies on
   * one of these elements is thrown away before it starts. */
  onEdits?: (wiped: readonly string[]) => void;
  /** C3: « annule » after a jump forward: the plan after `from` as it was (`before`); true once
   * the API gave it back (the lesson then goes back to `from`). */
  onPlanBack?: (from: string, before: string[]) => Promise<boolean>;
  /** X1: « oui » to the practice exercise offered at the end of the board: the API adds its
   * steps to the plan (the lesson goes on); false when it could not. X1b: `wish`, the student's
   * words after the yes (« oui, mais plus difficile » → « plus difficile »), a datum for the
   * statement; in « J'écoute » the lesson goes on in « Je participe ». */
  onPractice?: (wish: string, before?: Promise<unknown>, alone?: boolean) => Promise<boolean>; // R48: `alone`, the statement alone
  /** R48: the correction of the exercise asked (question `question`, 0: the whole): its step is added to the plan. */
  onCorrection?: (question: number) => Promise<boolean>;
}

/** V3: what the lesson screen does while the speech path speaks: the sentence being said shown
 * (karaoke of the answer's line), the board acts carried out at the end of their sentence. */
export interface HandLive {
  said: (text: string) => void;
  acts: (acts: BoardAct[]) => Promise<void>;
}

export interface HandReply {
  text: string;
  voiceUrl: string | null;
  forme?: "orale" | "tableau" | "recentrer" | "autrement"; // S13, S13b
  check?: string; // S13d: « C'est plus clair ? » (said at the end of `text`): the student may answer
  back?: { text: string; voiceUrl: string | null }; // S13d: « Bon, je reprends : … »
  said?: boolean; // already said aloud, or nothing to say (I2: a silence): no wait
  slower?: boolean; // I2: the decision's « ralentir »: the lesson one speed lower
  faster?: boolean; // I2: the decision's « accelerer »: one speed higher
  hold?: boolean; // I2: the decision waits (« attendre », « hold », « pause ») or failed; R33: kept only when the student asked to wait, or a question asked (`holdOnlyAsked`)
  leaves?: boolean; // R33: another board opens (« Mon cours »): the lesson stays paused
  show?: string[]; // S13v: the board elements pointed at while it is said (oral first)
  erase?: string[]; // I3: the board elements the decision erases (as it is said)
  ask?: boolean; // R2: false: the decision says it was no question (never pinned « Ta question »)
  asks?: boolean; // R10 (feedback 65): the answer ends on a question: the lesson waits, the answer box stays open
  stepBack?: string; // R10 (feedback 66): the step played again from its start (the board as before it)
  acts?: BoardAct[]; // C2: the board actions of the register, carried out at the end of the sentence said
  impossible?: { text: string; voiceUrl: string | null }; // C2: an action that cannot be done, said after
  jump?: { from: string; before: string[] }; // C3: a jump forward (« annule » brings back where we were)
  resume?: ResumeChoice; // R18: the tutor's reading of the answer to « On reprend ? »
  unclear?: boolean; // R19: the tutor did not understand (« preciser ») or failed: the sentence stays 6 s
  quick?: string[]; // A1: the decision's short answers to its question (buttons, 2 at most)
  kept?: boolean; // R21: said during the opening (nothing presented yet): asked again when step 1 starts
  spoken?: boolean; // V3: said sentence by sentence already (speech path): no voice, no reading time
  solution?: boolean; // V3: « je sais pas » a second time: the answer explained, the solution shown
  practice?: "oui" | "non" | "enonce"; // X1: the answer to the practice exercise offered, read by the API's code (step 0)
  practiceWish?: string; // X1b: the student's words after the yes (« plus difficile »)
}

export type BlockAction = BlockActionName; // S13b

/** R19: what the API says of a direct order. */
export interface OrderAnswer {
  type: "ordre" | "modele" | "stale" | "error";
  revenir?: string; // the step to go back to (« recommence l'étape N », « étape précédente »)
  impossible?: string; // said instead of the confirmation
}

/** S13: what made the student interrupt. S13d: « raised »: the step of a raised hand is over
 * (« Tu as une question ? »); « hand »: « J'ai une question ». */
export type Trigger = "hand" | "raised" | "typed" | "voice";
export const PTT_HOLD_MS = 300; // S13y: Space (or the microphone) held this long: push to talk
const TRACK_KEY = "griboard.micro.piste"; // S13y: "0": the recognition opens its own capture
const HEARD_KEY = "griboard.ecoute.dite"; // the listening sentence was shown once
// I2: the non-verbal sign of listening (no cached phrase said), and a fault said as such
export const LISTENING = "Je t'écoute…";
export const HAND_FAULT = "Je n'ai pas pu te répondre, un souci technique. Redis-le-moi quand tu veux.";
const DUCK_MS = 1500; // S13q: a voice heard lowers the tutor's voice this long (no words: back up)
const SENTINEL_RETRIES = 5; // S13q: the continuous recognition failing: started again this often
const HAND_LABEL = "J'ai une question (lever la main)"; // S13e: the one hand button

/** S12: the tutor ends its sentence before the hand is taken (cut after this time). S13: the
 * stop point (`stopPoint`) is within 2 s; this is the safety net. */
export const HAND_FINISH_MS = 3000;
/** S12: a raised hand with nothing said for this long: the lesson goes on. */
export const HAND_IDLE_MS = 20_000;

interface LogEntry {
  seg: number;
  who: "eleve" | "tuteur";
  text: string;
  ask?: boolean; // B0g: a real question (pinned « Ta question »), not an answer nor a choice
}

const CHROME_HIDE_MS = 3000; // phone in landscape: bars hidden again after a touch
const PHONE_FADE_MS = 3000; // MOB2: on a phone, the bars fade after this time without a touch
const QUIET_MS = 4000; // S11h: the floating controls grow quieter after this time without a gesture
/** S11h: screen px covered by the floating controls (top pills; bottom: answer bar, subtitle,
 * Gribou, the playback pill), on a computer and on a phone in landscape. */
const INSETS: Insets = { top: 64, right: 0, bottom: 124, left: 0 };
const TOP_GAP = 16; // free paper between the top pills and the first line (mock-up: text at 80 px)
const SUBTITLE_SHARE = 0.76; // C1: the subtitle of a notebook on a wide screen: ≈ 16 px at 1280 px (mock-up)
// MOB2: sideways, the subtitle's line (above the bottom pills) is kept free of the writing
const INSETS_COMPACT: Insets = { top: 48, right: 0, bottom: 84, left: 0 };
/** MOB1: a phone held upright: the board on top, under it the subtitle band (2 lines of
 * PORTRAIT_SUB_PX) and the band of the controls (measured). */
const PORTRAIT_SUB_PX = 15;
const COMPACT_SUB_PX = 14; // MOB2: sideways, one line of 14 px above the bottom pills
const PORTRAIT_SUB_BAND = Math.ceil(2 * PORTRAIT_SUB_PX * 1.35 + 16);
const NO_NOTES: ReadonlySet<string> = new Set(); // B1: the export draws the board with no note open

/** C1: the portrait of the tutor of this lesson, a small disc in the top-right pill (a click:
 * the settings, where the tutor is chosen). Nothing while the list of tutors is not known. */
function TutorChip({ setting, onClick }: { setting: string; onClick: () => void }) {
  const list = useTutors();
  if (!list) return null;
  const tutor = chosenTutor(list, setting);
  return (
    <button className="tutor-chip" data-action="tutor" data-tutor={tutor.id} onClick={onClick}
      aria-label={`Ton tuteur : ${tutor.name}`} title={`Ton tuteur : ${tutor.name} (clic : en changer)`}>
      {/* eslint-disable-next-line @next/next/no-img-element -- a small static SVG portrait */}
      <img src={portraitUrl(tutor.id)} alt="" width={26} height={26} />
    </button>
  );
}

/** C1: the two round buttons of the bottom field (drawn, no emoji: the same on every system). */
function MicIcon() {
  return (
    <svg className="glyph" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
    </svg>
  );
}
function HandIcon() {
  return (
    <svg className="glyph" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12M11 11V4a1.5 1.5 0 0 1 3 0v7M14 11V5.5a1.5 1.5 0 0 1 3 0V14M17 12.5V9a1.5 1.5 0 0 1 3 0v6a7 7 0 0 1-7 7h-1a7 7 0 0 1-5.6-2.8L3.3 15a1.6 1.6 0 0 1 2.5-2L8 15" />
    </svg>
  );
}

function useMedia(query: string): boolean {
  const [match, setMatch] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const update = () => setMatch(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, [query]);
  return match;
}

export function LessonScreen({ name, prepared, testSpeed, showFps, delay, live, onFont, resumeFrom }: LessonScreenProps) {
  const scenario = prepared.scenario;
  const cahier = prepared.layout?.cahier;
  const rootRef = useRef<HTMLDivElement>(null);
  const frameRef = useRef<HTMLDivElement>(null);

  // Settings, kept in the browser.
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    Promise.resolve(loadSettings(window.localStorage)).then((s) => {
      setSettings(s);
      setLoaded(true);
    });
  }, []);
  const set = useCallback(<K extends keyof Settings>(k: K, v: Settings[K]) => {
    setSettings((s) => {
      const out = { ...s, [k]: v };
      // P1: only this setting over the stored ones (the mode or the tutor saved meanwhile stay)
      saveSettings(window.localStorage, { ...loadSettings(window.localStorage), [k]: v });
      return out;
    });
  }, []);
  const chooseWriting = useBoardWriting(loaded, settings, set); // B1: also on the account

  const reduced = useMedia("(prefers-reduced-motion: reduce)");
  const compact = useMedia("(max-height: 500px)"); // phone in landscape
  const portrait = useMedia("(orientation: portrait) and (max-width: 600px), (orientation: portrait) and (pointer: coarse) and (max-width: 1024px)");
  // C3: light like the mock-up whatever the device (the paper since S08g, the interface too);
  // "Tableau sombre" turns the paper and the interface dark together
  const boardTheme: Theme = settings.darkBoard ? "dark" : "light";
  const theme: Theme = boardTheme;
  const font = FONTS.find((f) => f.key === settings.font) ?? DEFAULT_FONT;
  // S08n: the lines of the notebook are cut with the student's font (by the API)
  const fontKey = loaded ? settings.font : null;
  // S11c: the loader asks the API to say the next steps or not
  const voiceKey = loaded ? settings.voice : null;
  useEffect(() => {
    if (voiceKey !== null) live?.onVoice?.(voiceKey);
  }, [voiceKey]); // eslint-disable-line react-hooks/exhaustive-deps -- only when the setting changes
  // S11d: another tutor during the lesson (the loader asks the API, the next beats change voice)
  const tutorKey = loaded ? settings.tutor : null;
  const [voiceNote, setVoiceNote] = useState(false); // S13: the voice changes at the next step
  useEffect(() => {
    if (!voiceNote) return;
    const t = window.setTimeout(() => setVoiceNote(false), 4000);
    return () => window.clearTimeout(t);
  }, [voiceNote]);
  const tutorPick = live?.tutorPick ?? "";
  useEffect(() => {
    if (loaded && tutorPick) void Promise.resolve().then(() => set("tutor", tutorPick));
  }, [loaded, tutorPick, set]);
  useEffect(() => {
    if (tutorKey !== null) live?.onTutor?.(tutorKey);
  }, [tutorKey]); // eslint-disable-line react-hooks/exhaustive-deps -- only when the setting changes
  // S13d: a short notice (a pill at the top, 3 s) when a setting changes during the lesson
  const [notice, setNotice] = useState("");
  const noticeSeq = useRef(0);
  const showNotice = (text: string | null) => {
    if (!text) return;
    const n = ++noticeSeq.current;
    setNotice(text);
    window.setTimeout(() => noticeSeq.current === n && setNotice(""), NOTICE_MS);
  };
  const newTutor = useRef<string | null>(null); // « Voici Léa » once its voice is heard
  const setSetting = <K extends keyof Settings>(k: K, v: Settings[K]) => {
    set(k, v);
    if (k === "gribou") set("gribouChoisi", true); // S13u: the student's choice wins over the level
    if (!started) return;
    showNotice(settingNotice(k, v, { gribouAsks: live?.mode === "interactif" }));
    if (k === "tutor" && live?.onTutor) newTutor.current = String(v);
  };
  useEffect(() => {
    if (fontKey) onFont?.(fontKey);
  }, [fontKey]); // eslint-disable-line react-hooks/exhaustive-deps -- only when the font changes

  // Player.
  const control = useRef<PlayerControl | null>(null);
  const [fullNotebook, setFullNotebook] = useState(false);
  const [perf, setPerf] = useState<Perf | null>(null);
  // progressive generation: live (S08h), every segment received so far is ready and the next
  // one waits; or simulated by ?retard=temps:N:ms (tests): beats from N on come later
  const [lateCame, setLateCame] = useState(false);
  const liveDone = live?.done ?? true;
  const playableSteps = live?.playable;
  const isLive = !!live;
  const liveReady = useMemo(() => {
    if (!isLive) return undefined;
    const all = withTransitions(buildLesson(scenario, READING_CPS), scenario, true); // S11f: same segments
    const cut = playableSteps ?? scenario.steps.length;
    if (liveDone && cut >= scenario.steps.length) return undefined;
    // S08k2: not past a step whose next one is being written again or prepared
    const i = all.findIndex((sg) => sg.step >= cut);
    return i < 0 ? all.length : i;
  }, [isLive, liveDone, scenario, playableSteps]);
  const ready = liveReady ?? (delay?.kind === "temps" && !lateCame ? delay.from : undefined);
  const voiceOn = loaded && settings.voice;
  const voiceClock = useVoiceClock();
  // S11f: the passages through the plan play while the camera follows the lesson
  const [following, setFollowing] = useState(true);
  // A2: the check at the end of an answer zone answered: closeHand goes back to the lesson
  const zoneBack = useRef(false);
  const zoneResume = useRef<() => void>(() => undefined); // `resumeNow`, for the zone's end
  // R18: a question answered on the page: its mini-step (rank > `pageWait`) is awaited there
  const [pageWait, setPageWait] = useState<number | null>(null);
  // R18: a page holds every mini-step written on it (a question asked while it was open)
  const pageOf = useMemo(() => pageOfSteps(cahier?.annexes), [cahier]);
  const annexIds = useMemo(() => new Set(pageOf.keys()), [pageOf]);
  const closedRef = useRef<ReadonlySet<string>>(new Set()); // pages closed by the student: no question
  /** R18: the steps of the page `stepId` is written on (itself alone when it has none). */
  const pageMates = useCallback((stepId: string) => {
    const root = pageOf.get(stepId);
    return root ? [...pageOf].filter(([, r]) => r === root).map(([s]) => s) : [stepId];
  }, [pageOf]);
  const lastOfPage = useCallback((stepId: string) => {
    const mates = new Set(pageMates(stepId));
    let last = stepId;
    for (const st of scenario.steps) if (mates.has(st.id)) last = st.id;
    return last === stepId;
  }, [pageMates, scenario]);
  // R18: « On reprend ? » at the end of the page only (its last mini-step written so far)
  const atAnnexEnd = useCallback((stepId: string) => annexIds.has(stepId) && lastOfPage(stepId) && !closedRef.current.has(stepId), [annexIds, lastOfPage]);
  // S13ze: the sentence cut is said again after an answer on the board (lib/lesson/detour.ts)
  const detour = useRef<Detour | null>(null);
  const [haltAt, setHaltAt] = useState<number | null>(null);
  // R25: an element played again in place (« recommence la vallée »): its segments, and the
  // lesson time to come back to once the last one is said
  const redrawBack = useRef<{ at: number; from: number; to: number } | null>(null);
  // R33 (DECISIONS 12/12 18 h 24): « Où en es-tu ? » (SN4, R6, R8) removed: the lesson stops at
  // the end of a step only for the page of an answer (A2)
  const atStepEnd = atAnnexEnd;
  // T4: the clock waits for the camera's glide at the start of a beat (set once shots exist)
  const settles = useRef<number[]>([]);
  const settle = useCallback((i: number) => settles.current[i] ?? 0, []);
  const p = usePlayer(scenario, {
    settle,
    haltAt,
    pauseAtStepEnd: atStepEnd,
    stepMode: settings.stepMode, onPerf: showFps ? setPerf : undefined, controlRef: control, ready,
    voices: voiceOn ? live?.voices : undefined, voicePause: live?.voicePause, voicePauses: live?.voicePauses, voiceStepPause: live?.voiceStepPause, voiceClock,
    transitions: following,
  });
  const { seg, pos, state, status, lesson, setSpeed, setPlaying } = p;
  const speedNow = useRef(p.speed); // R6: the real speed, for a change asked aloud
  useEffect(() => {
    speedNow.current = p.speed;
  }, [p.speed]);
  useEffect(() => {
    if (loaded) setSpeed(testSpeed ?? settings.speed);
  }, [loaded, testSpeed, settings.speed, setSpeed]);
  useEffect(() => {
    (window as unknown as { __cahier?: unknown }).__cahier = {
      full: (on: boolean) => setFullNotebook(on), // tests: the whole notebook, full height
      camera: () => prepared.layout?.cahier?.camera ?? [], // tests: views, blocks and figures
      blocks: () => prepared.layout?.cahier?.blocks ?? [], // tests: where each block was laid out
      zones: () => prepared.layout?.cahier?.zones ?? null, // tests (T4): the four named zones
      vierges: () => prepared.layout?.cahier?.vierges ?? [], // tests (T4): the blank zones opened
    };
    (window as unknown as { __player?: unknown }).__player = {
      speed: (v: number) => setSpeed(v), // tests only
      seekTime: (t: number) => control.current?.seekTime(t),
      seekEnd: (i: number) => control.current?.seekEnd(i),
      segments: () => control.current?.segments() ?? [],
      motions: () => control.current?.motions() ?? [],
      play: () => control.current?.play(),
    };
  }, [setSpeed, prepared.layout]);
  const [started, setStarted] = useState(false);
  useEffect(() => {
    if (!started || delay?.kind !== "temps") return;
    const id = window.setTimeout(() => setLateCame(true), delay.ms);
    return () => window.clearTimeout(id);
  }, [started, delay]);
  // a figure generated late (?retard=figure:id:ms): its place is reserved until it comes
  const [figureCame, setFigureCame] = useState(false);
  const lateFigure = delay?.kind === "figure" ? delay.id : null;
  const lateFigureDrawn = !!lateFigure && state.els.some((e) => e.id === lateFigure);
  useEffect(() => {
    if (!lateFigureDrawn || figureCame || delay?.kind !== "figure") return;
    const id = window.setTimeout(() => setFigureCame(true), delay.ms);
    return () => window.clearTimeout(id);
  }, [lateFigureDrawn, figureCame, delay]);
  const pendingFigures = useMemo(() => (lateFigure && !figureCame ? new Set([lateFigure]) : undefined), [lateFigure, figureCame]);
  // S08l: a lesson « au fil » waiting too long at the missing part (a step or its preparation
  // that does not come) stops there too, with the same card
  const liveWaiting = !!live && started && status === "loading";
  const [stalled, setStalled] = useState(false);
  // S13n: ?dev=1, the whole reason on the stop card (only shown in the browser, after the start)
  const [devMode] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).get("dev") === "1");
  const [retries, setRetries] = useState(0);
  const stallMs = live?.stallMs ?? LIVE_STALL_MS;
  const stallHeld = !!live?.stallHeld;
  const stallBeat = live?.stallBeat ?? 0;
  useEffect(() => {
    if (!liveWaiting || stallHeld) return;
    const id = window.setTimeout(() => setStalled(true), stallMs);
    return () => {
      window.clearTimeout(id);
      setStalled(false);
    };
  }, [liveWaiting, stallMs, retries, stallHeld, stallBeat]);
  // S13s: at the start, the plan or step 1 late after « Bonjour »: one sentence, the hook on
  // the subject (written at the click) or, late, one generic sentence from the tutor's cache
  const atOpening = liveWaiting && OPENING.has(scenario.steps[seg.step]?.id ?? "");
  const waitSaid = useRef(false);
  const holdWait = !!live?.holdWait;
  // S13zf: the start stopped on a card: its phrase goes through the lesson's voice player, after
  // « Bonjour … ! » (never a second audio player, never over another voice)
  const cardSay = live?.cardSay ?? null;
  const cardSaid = useRef("");
  useEffect(() => {
    if (!atOpening || !cardSay || cardSaid.current === cardSay.url) return;
    cardSaid.current = cardSay.url;
    waitSaid.current = true; // no wait phrase after it either
    void Promise.resolve(live?.onSayUrl?.(cardSay.url, cardSay.text)).catch(() => undefined);
  }, [atOpening, cardSay]); // eslint-disable-line react-hooks/exhaustive-deps -- once per card
  useEffect(() => {
    if (!atOpening || waitSaid.current || holdWait) return;
    const id = window.setTimeout(() => {
      waitSaid.current = true;
      void (async () => {
        const hooked = await Promise.resolve(live?.onHook?.()).catch(() => false);
        if (!hooked) await Promise.resolve(live?.onRelance?.("accueil")).catch(() => undefined);
      })();
    }, WAIT_PHRASE_FIRST_MS);
    return () => window.clearTimeout(id);
  }, [atOpening, holdWait]); // eslint-disable-line react-hooks/exhaustive-deps -- once per lesson
  const retryLive = () => {
    setStalled(false);
    setRetries((r) => r + 1);
    live?.onRetry?.();
  };
  const liveStop = (!!live?.stopped || stalled) && liveWaiting; // at the missing part, not before
  // S13n: the case and its exact reason, on the card, in the console and in the API log
  const stopWhy: StopReason | null = !liveStop ? null : { ...(live?.stopped && live.stopWhy ? live.stopWhy : { kind: "delai", reason: delayText(stallMs) }), step: scenario.steps[seg.step]?.id };
  const stopKey = stopWhy ? `${stopWhy.kind}|${stopWhy.reason}|${retries}` : "";
  useEffect(() => {
    if (stopKey && stopWhy) reportStop(live?.lessonId, stopWhy);
  }, [stopKey]); // eslint-disable-line react-hooks/exhaustive-deps -- once per stop
  // S13n: a page that freezes (4th case) is written in the API log by a worker
  const freezeInfo = useRef("");
  const freezeNow = `étape ${scenario.steps[seg.step]?.id ?? "?"} · temps ${pos.seg} · ${status}`;
  useEffect(() => {
    freezeInfo.current = freezeNow;
  }, [freezeNow]);
  const lessonId = live?.lessonId;
  useEffect(() => (lessonId ? watchFreeze(lessonId, () => freezeInfo.current) : undefined), [lessonId]);
  // F1: the waits of the player (between two beats, between two steps) and the freezes of the
  // page, sent to the API at the end of the lesson (and when the page is left)
  const fluidity = useRef<FluidityMeter | null>(null);
  useEffect(() => {
    if (!lessonId) return;
    const meter = new FluidityMeter(OPENING);
    fluidity.current = meter;
    let frames: PerformanceObserver | null = null;
    try {
      frames = new PerformanceObserver((list) => {
        if (!document.hidden) for (const e of list.getEntries()) meter.frame(e.duration);
      });
      frames.observe({ type: "long-animation-frame" });
    } catch {
      frames = null; // not Chrome: the waits only
    }
    const send = () => postFluidity(lessonId, meter.report());
    window.addEventListener("pagehide", send);
    return () => {
      frames?.disconnect();
      window.removeEventListener("pagehide", send);
      send();
      fluidity.current = null;
    };
  }, [lessonId]);
  const fluidStep = scenario.steps[seg.step]?.id ?? "";
  useEffect(() => {
    fluidity.current?.tick(status === "loading", fluidStep, performance.now());
    if (status === "ended" && lessonId && fluidity.current) postFluidity(lessonId, fluidity.current.report());
  }, [status, fluidStep, lessonId]);
  const visualizing = started && !liveStop && (p.nextMissing || status === "loading" || p.voiceWait || (lateFigureDrawn && !figureCame));

  // Camera of the notebook (cahier): follows the view of each beat; the student may scroll.
  // S08f: the move to the next beat and its figures' glides start in the pause before it; the
  // last beat of a section ends on a step back over it.
  const planView = useMemo(() => programmeView(scenario, prepared.layout ?? undefined, VIEW_W, VIEW_H), [scenario, prepared.layout]);
  const shots = useMemo(
    () => (cahier ? cameraShots(lesson, cahier, { view: planView, back: TRANSITION_TAIL }) : []),
    [cahier, lesson, planView],
  );
  const settleList = useMemo(() => (cahier && !reduced ? settleTimes(lesson, shots) : []), [cahier, reduced, lesson, shots]);
  useEffect(() => {
    settles.current = settleList;
  }, [settleList]);
  const glides = useMemo(() => (cahier && prepared.layout ? figureGlides(lesson, prepared.layout) : new Map()), [cahier, prepared.layout, lesson]);
  const place = cahier ? placeOf(lesson, shots, pos.seg, pos.t) : pos.seg;
  const moves = useMemo(() => figureMoves(glides, place), [glides, place]);
  // S11h: the notebook fills the screen; the view of the beat lands where no control covers it
  const [screen, setScreen] = useState<[number, number]>([0, 0]);
  const [barExtra, setBarExtra] = useState(0); // the answer bar, taller than the room kept for it
  // C1: the top pills, measured: the view of a beat starts under them, whatever their height
  const topRef = useRef<HTMLElement>(null);
  const [topH, setTopH] = useState(0);
  useEffect(() => {
    const el = topRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(() => setTopH(el.offsetHeight));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  // MOB1: upright, the band of the controls at the bottom, measured
  const footRef = useRef<HTMLElement>(null);
  const kb = useKeyboardInset(); // MOB1: the keyboard of a phone, open
  const [footH, setFootH] = useState(0);
  useEffect(() => {
    const el = footRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(() => setFootH(el.offsetHeight));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  const insets = useMemo<Insets>(() => {
    if (portrait) {
      // the board stops above the subtitle band; the answer bar, when open, covers the controls
      return { top: Math.max(INSETS_COMPACT.top, topH ? topH + 8 : 0), right: 0, left: 0, bottom: Math.max(footH, 96) + PORTRAIT_SUB_BAND + barExtra + kb };
    }
    const base = compact ? INSETS_COMPACT : INSETS;
    return { ...base, top: Math.max(base.top, topH ? topH + TOP_GAP : 0), bottom: base.bottom + barExtra + kb };
  }, [compact, portrait, barExtra, topH, footH, kb]);
  // S13g: waiting for a step that opens the next section, the camera waits on the « Au
  // programme » (next item highlighted) until the step comes and its passage ticks it
  // R48 (trial of 15/12, 17 h 40): never while the step just played still has to be closed (a
  // wrong answer or « je ne sais pas » at its question: the next step starts with its take-up,
  // « il fallait… »): the camera waits at the end of the step, the programme comes after
  const [missed, setMissed] = useState<ReadonlySet<string>>(() => new Set());
  const miss = (id: string) => setMissed((m) => (m.has(id) ? m : new Set(m).add(id)));
  const lastId = lesson[lesson.length - 1]?.stepId ?? "";
  const toClose = missed.has(lastId) || p.choices[lastId]?.correct === false;
  const planWait = liveWaiting && following && planView && !toClose ? waitsOnPlan(scenario, lastId) : null;
  const [waitedFor, setWaitedFor] = useState<string | null>(null);
  useEffect(() => {
    if (planWait) setWaitedFor(planWait); // eslint-disable-line react-hooks/set-state-in-effect -- remembered for the passage
  }, [planWait]);
  const ahead = !!planWait || (!!waitedFor && seg?.kind === "transition" && seg.stepId === waitedFor && pos.t < TICK[1]);
  // S13q: an annex page closed by the student: the camera is back on the notebook at once
  const [closedAnnex, setClosedAnnex] = useState<ReadonlySet<string>>(() => new Set());
  const mainView = useMemo(() => (cahier ? mainViewAt(shots, pos.seg, inAnnex) : null), [cahier, shots, pos.seg]);
  // R48 (2nd trial of 15/12, A): the board finished: the camera goes to the « Au programme », the
  // tutor says it is finished and the last line is ticked, before the exercise is offered
  // (0: not yet, 1: on the way to the programme, 2: ticked and said, 3: over)
  const [endStage, setEndStage] = useState(0);
  const endOnPlan = p.ended && !!live && following && !!planView && (endStage === 1 || endStage === 2);
  const endOpen = p.ended && !!live && endStage < 2; // its last line not ticked yet
  const liveView = (planWait || endOnPlan) && planView ? planView : cahier ? cameraAt(lesson, shots, pos.seg, pos.t) : ([0, 0, VIEW_W, VIEW_H] as const);
  const beatView = closedAnnex.has(seg?.stepId ?? "") && mainView ? mainView : liveView;
  // C2: what the student's actions changed on the board (erased, highlighted, coloured, the
  // writing size) and its undo / redo history (one transaction per request)
  const [edits, setEdits] = useState<Edits>(NO_EDITS);
  const editsNow = useRef<Edits>(NO_EDITS);
  const boardHist = useRef<History>(NO_HISTORY);
  const [actNote, setActNote] = useState("");
  // R19: the sentence said (final words) shown above the bar, gone 1.5 s after the action
  const [heardLine, setHeardLine] = useState("");
  const heardTimer = useRef(0);
  const showHeard = (text: string) => {
    window.clearTimeout(heardTimer.current);
    setHeardLine(text);
  };
  const heardGone = (done: boolean) => {
    window.clearTimeout(heardTimer.current);
    heardTimer.current = window.setTimeout(() => setHeardLine(""), heardFor(done));
  };
  useEffect(() => () => window.clearTimeout(heardTimer.current), []);
  const lastOrder = useRef(0); // R19: when the last direct order was carried out
  // C2: the writing bigger for the rest of the lesson: the view followed is narrower (the camera
  // keeps following the lesson; before, a zoom of the notebook that left the live view)
  const sized = cahier ? sizedView(beatView as [number, number, number, number], edits.size, VIEW_W) : (beatView as [number, number, number, number]);
  // MOB1: a narrow screen (a phone held upright): the view keeps what the beat writes, readable
  const usefulW = screen[0] - insets.left - insets.right;
  const usefulH = screen[1] - insets.top - insets.bottom;
  const onPlanView = !!(planWait || endOnPlan) && !!planView;
  const planCard = useMemo(() => (cahier ? programmeCard(scenario, prepared.layout ?? undefined) : null), [cahier, scenario, prepared.layout]);
  // MOB2: on the « Au programme » (waiting for a step, its passage, the end), upright: the
  // view narrowed on its card, readable (before: the whole board, tiny)
  // sideways (a phone in landscape): less height, the text bigger (MOB2, iPhone of 19/12)
  const placed = useMemo(() => (cahier ? blocksAt(cahier.blocks, prepared.layout?.els ?? {}, lesson, pos.seg) : []), [cahier, prepared.layout, lesson, pos.seg]);
  const phone = !!cahier && !!seg && usefulW > 0 && usefulH > 0 && (usefulW < usefulH || compact);
  const onPlan = onPlanView || seg?.kind === "transition";
  const [bx, by, bw, bh] = phone
    ? phoneView(sized, ownBoxes(lesson, pos.seg, placed, pos.t), stepTexts(lesson, pos.seg, placed), planCard?.box ?? null, onPlan, usefulW / usefulH, compact)
    : sized;
  // a new box only when a number changes (the camera starts a move on a new target)
  const camTarget = useMemo(
    () => (cahier ? screenView([bx, by, bw, bh], screen, insets) : ([bx, by, bw, bh] as [number, number, number, number])),
    [cahier, screen, insets, bx, by, bw, bh],
  );
  // S13m: the annex pages (a mini-step on a page of its own): the student moves inside them
  const pages = useMemo(() => cahier?.annexes?.map((a) => a.box) ?? [], [cahier]);
  const camera = useCamera(camTarget, cahier?.height ?? VIEW_H, reduced, cahier ? screenEdges(screen, insets) : undefined, pages);
  // R49: the answer zones the lesson came back from are faded (full again in free view)
  const fadedClosed = new Set([...closedAnnex].filter((id) => id !== seg?.stepId));
  const fadedZonesCss = fadedCss(fadedElements(scenario.steps, fadedClosed, camera.follow), [...fadedClosed]);
  // C3: at the start of a lesson the camera goes down to step 1 and leaves the end of the « Au
  // programme » behind the top right pill: that strip is not shown (the whole card comes back
  // with a passage through the plan, or when the student moves the notebook)
  const planTucked = !!planCard && camera.follow && tuckedUnderTop(planCard.box, camTarget, screen[1], insets.top);
  const planTuckedCss = planTucked && planCard!.ids.every((id) => /^[\w-]+$/.test(id))
    ? `${planCard!.ids.map((id) => `.lesson-frame svg.board [data-el="${id}"]`).join(", ")} { opacity: 0; }`
    : "";
  // A2 (« tableau sans fin »): an answer is written in a zone of the board right of the
  // notebook; the camera glides there and back (no page over the notebook any more). A student
  // who moved or zoomed the board is never brought back by force: « Revenir à la leçon ».
  const onAnnex = !!cahier && inAnnex([bx, by, bw, bh]);
  // S13m: the answer is being written: the lesson waits for it (lib/lesson/annex-hold.ts)
  const wait = live?.annexWait ?? null;
  const [annexUsed, setAnnexUsed] = useState(0);
  if (wait && onAnnex && annexUsed !== wait.n) setAnnexUsed(wait.n);
  const annexPending = !!cahier && !!wait && wait.n !== annexUsed && !onAnnex ? wait.title : null;
  const backRef = useRef<(stepId: string | undefined) => boolean>(() => false); // S13ze: `backFromAnnex`
  // S08j: the student moves the notebook like a map (drag, wheel, pinch); keys below
  usePanGestures(frameRef, cahier ? camera : undefined);
  // A2: « − » / « + » (40 to 100 %, around the middle of the view) and « Vue d'ensemble » (the
  // whole board): the student's own view, never taken back by force (« Revenir à la leçon »)
  const zoomStep = (dir: 1 | -1) => {
    const v = camera.aim(); // quick clicks: from where the last one goes
    // 100 %: the lesson's own view on this screen (the notebook's width), whatever its size
    const z = zoomOf(v) * (screenView([0, 0, VIEW_W, VIEW_H], screen, insets)[2] / VIEW_W);
    const next = zoomStepped(z, dir);
    if (Math.abs(next - z) < 1e-3) return;
    camera.zoomAt(next / z, v[0] + v[2] / 2, v[1] + v[3] / 2, true);
  };
  const showOverview = () => {
    const boxes = pages;
    const whole: [number, number, number, number] = [0, 0, boardWidth(boxes), boardHeight(cahier?.height ?? VIEW_H, boxes)];
    camera.look(screenView(overviewBox(whole), screen, insets, 1), true);
  };
  // the camera comes after the player (its target is the lesson's): its « Suivez-moi » state goes back
  // to the player one render later
  // eslint-disable-next-line react-hooks/set-state-in-effect -- mirrors the camera's state
  useEffect(() => setFollowing(!cahier || camera.follow), [cahier, camera.follow]);

  // Pause and resume (cahier): the lesson is kept in the browser for a later visit.
  // S11g: a lesson « au fil » is kept under its session (a page loaded again takes it up)
  const keptName = live ? (live.resumeKey ?? "") : name;
  const resumable = !!cahier && !!keptName;
  const [resume, setResume] = useState<Saved | null>(() => (!resumable ? null
    : loadResume(window.localStorage, keptName, lesson.length) ?? (resumeFrom ? loadResumeAtStep(window.localStorage, resumeFrom, lesson) : null)));
  // SN4: a board opened again shows its last state behind the card (nothing plays before
  // « Reprendre »), with a one-sentence recall and the next objective
  useEffect(() => {
    if (!resume) return;
    if (resume.ended) return p.finish(); // B0g: a finished board shows whole behind the card
    p.restore(resume.seg, resume.shown, resume.decided);
    p.setPlaying(false);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- once, when the page opens
  const revisit = useMemo(() => (resume ? revisitNote(scenario, lesson[resume.seg]?.stepId) : null), [resume, scenario, lesson]);
  useEffect(() => {
    if (!resumable || !started) return;
    // B0g (test of 10/12, point 9): a finished board is kept as finished (opened again: « Reprendre »
    // shows it whole with the end card, or « Revoir depuis le début »)
    if (p.ended) saveResume(window.localStorage, keptName, { seg: pos.seg, shown: [...p.shown], decided: [...p.decided], at: Date.now(), step: lesson[pos.seg]?.stepId, ended: true });
    else if (pos.seg > 0)
      saveResume(window.localStorage, keptName, { seg: pos.seg, shown: [...p.shown], decided: [...p.decided], at: Date.now(), step: lesson[pos.seg]?.stepId });
  }, [resumable, started, p.ended, pos.seg, p.shown, p.decided, keptName, lesson]);
  useEndOverview(cahier ? camera : undefined, cahier?.height, screen, insets, live?.overview ?? 0); // A3
  // A3: « Revoir le tableau »: from the start, with what is there (nothing asked again)
  const replayKey = live?.replay ?? 0;
  useEffect(() => {
    if (!replayKey) return;
    clearResume(window.localStorage, keptName);
    camera.backToLive();
    p.restore(0, [], []);
  }, [replayKey]); // eslint-disable-line react-hooks/exhaustive-deps -- once per « Revoir »
  const [askEnd, setAskEnd] = useState(false); // A3: « Terminer » asks first
  const liveEnded = live?.onEnded;
  useEffect(() => {
    if (started && p.ended && !live) liveEnded?.(); // S13k (live lessons: R28 asks first, below)
  }, [started, p.ended]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when it ends
  // the plan stays folded (a small tab), and opens for a moment when a step is ticked
  const [planOpen, setPlanOpen] = useState(false);
  // C1: the menu « ⋯ » of the top-right pill (sound, subtitles, history, report, full screen,
  // settings, « Passer à Major »): closed by Escape or a click outside
  const [moreOpen, setMoreOpen] = useState(false);
  const moreRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!moreOpen) return;
    const modal = () => !!document.querySelector('[role="dialog"][aria-modal="true"]'); // the window opened from the menu
    const down = (e: PointerEvent) => {
      if (!modal() && !moreRef.current?.contains(e.target as Node)) setMoreOpen(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || modal()) return;
      e.stopPropagation();
      setMoreOpen(false);
      moreRef.current?.querySelector<HTMLElement>(".more-toggle")?.focus();
    };
    document.addEventListener("pointerdown", down, true);
    document.addEventListener("keydown", key, true);
    return () => {
      document.removeEventListener("pointerdown", down, true);
      document.removeEventListener("keydown", key, true);
    };
  }, [moreOpen]);
  const [planFlash, setPlanFlash] = useState(false);
  // SG2: the guided tour opens the menu « ⋯ » while it shows it, and pauses the lesson
  useEffect(() => onVisiteOpen((what, open) => what === "menu" && setMoreOpen(open)), []);

  // Felt-pen noise.
  const felt = useRef<FeltSound | null>(null);
  const unlockSound = () => {
    if (!(settings.felt > 0)) return;
    felt.current ??= new FeltSound();
    felt.current.unlock();
  };
  const [earOn, setEarOn] = useState(false); // SN3: a voice is heard: the pen stops, its noise too
  const drawing = status === "playing" && penActive(state) && !earOn;
  // S11g2: lowered while the tutor speaks (a beat with a said text, the voice on)
  const speaking = drawing && settings.voice && !!seg.say && !p.waiting;
  // S13zf (replaces S13e): a hidden tab does not pause the lesson: it goes on, voice included;
  // only the felt-pen noise is cut while the tab is hidden
  const [away, setAway] = useState(false);
  const [remarking, setRemarking] = useState(false); // BETA1: the bubble « Remarque » is open
  // S13p: the noise follows the stroke (a rub per letter, silent on spaces), in tenths
  const rub = drawing ? Math.round(penStroke(state) * 10) / 10 : 0;
  const wasSpeaking = useRef(speaking);
  useEffect(() => {
    const follow = wasSpeaking.current === speaking;
    wasSpeaking.current = speaking;
    felt.current?.set(away || pageHidden() ? 0 : feltGain(settings.felt, drawing, speaking) * rub, follow);
  }, [drawing, speaking, settings.felt, away, rub]);
  // SN2: a small cap noise when the pen changes colour (at the level of the felt noise, cut
  // with it; never twice within CAP_GAP_MS)
  const ink = drawing ? penColor(state) : null;
  const lastInk = useRef<{ color: string | null; at: number }>({ color: null, at: 0 });
  useEffect(() => {
    if (!ink) return;
    const last = lastInk.current;
    const now = performance.now();
    if (capChange(last.color, ink, now - last.at) && !away && !pageHidden()) {
      felt.current?.cap(feltGain(settings.felt, true, speaking));
      last.at = now;
    }
    last.color = ink;
  }, [ink, away, settings.felt, speaking]);

  // Previous boards: stack of thumbnails.
  const boards = useMemo(() => boardOfSegments(scenario, lesson), [scenario, lesson]);
  const [stack, dispatch] = useReducer(stackReducer, initialStack(0));
  useEffect(() => dispatch({ type: "board", board: state.board }), [state.board]);
  const snapshots = useMemo(() => {
    const out = new Map<number, BoardState>();
    for (let b = 0; b < state.board; b++) {
      const i = lastSegmentOfBoard(boards, lesson, p.shown, b, pos.seg);
      if (i < 0) continue;
      const st = stateAt(scenario, lesson, { seg: i, t: lesson[i].dur }, p.shown, p.tracks);
      out.set(b, { ...st, els: st.els.filter((e) => !e.isAsk) });
    }
    return out;
  }, [state.board, boards, lesson, p.shown, p.tracks, scenario, pos.seg]);
  const wasPlaying = useRef(false);
  const openBoard = (b: number) => {
    wasPlaying.current = status === "playing";
    if (wasPlaying.current) p.setPlaying(false);
    dispatch({ type: "open", board: b });
  };
  const closeBoard = () => {
    dispatch({ type: "close" });
    if (wasPlaying.current) p.setPlaying(true);
    wasPlaying.current = false;
  };

  // I3: the elements the tutor erased at the student's request (the decision's `effacer`)
  // Reduced motion: strokes and texts are traced faster (same lesson timing).
  // R27: what a going back keeps on the board (title, programme, the answer zones)
  const [carried, setCarried] = useState<Carried>(NO_CARRIED);
  const carriedNow = useRef<Carried>(NO_CARRIED);
  const shownState = useMemo<BoardState>(() => {
    const st = withCarried(ahead ? planAhead(state) : endOpen ? planBeforeEnd(state) : state, carried);
    if (!reduced) return editedBoard(st, edits);
    return editedBoard({ ...st, els: st.els.map((e) => (e.draw > 0 && e.draw < 1 && !e.isAsk ? { ...e, draw: Math.min(1, e.draw * 2.5) } : e)) }, edits);
  }, [state, reduced, ahead, endOpen, edits, carried]);
  const inks = useMemo(() => inksOf(edits), [edits]);
  // SN3: the student's voice is heard: the writing freezes and « Je t'écoute… » shows at once,
  // before any word is recognised (ear.ts); the lesson shows again as it is when it is over
  const [held, setHeld] = useState<BoardState | null>(null);
  const shownNow = useRef(shownState);
  useEffect(() => {
    shownNow.current = shownState;
  }, [shownState]);
  const ear = useRef<Ear | null>(null);
  useEffect(() => {
    ear.current = new Ear((on) => {
      setHeld(on ? shownNow.current : null);
      setEarOn(on);
    });
    return () => ear.current?.stop();
  }, []);
  const boardState = heldBoard(shownState, held);
  // S13v: what is drawn (sent with an intervention) and the blocks pointed at while answering
  const elsNow = useRef(shownState.els);
  useEffect(() => {
    elsNow.current = shownState.els;
  }, [shownState.els]);
  // Q1: the board of the traces (ids visible, step played, time in it), read at the end of the
  // student's speech and once the answer is over
  useEffect(() => {
    oralTimes.board = () => oralBoard(elsNow.current, editsNow.current.wiped, lesson[pos.seg]?.stepId ?? "", pos.t);
    return () => {
      oralTimes.board = null;
    };
  });
  const [pointed, setPointed] = useState<string[]>([]);
  const pointRun = useRef(0);
  const pointStop = useRef<() => void>(() => undefined);

  // Frame size (subtitle lines are cut to its width).
  const [frameW, setFrameW] = useState(1280);
  useEffect(() => {
    const el = frameRef.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => {
      setFrameW(e.contentRect.width);
      setScreen([e.contentRect.width, e.contentRect.height]);
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // Full screen.
  // the screen is rendered in the browser only (no server rendering): document is there
  const [fsOk] = useState(() => !!document.fullscreenEnabled);
  const [fs, setFs] = useState(false);
  useEffect(() => {
    const update = () => setFs(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", update);
    return () => document.removeEventListener("fullscreenchange", update);
  }, []);
  const toggleFullscreen = useCallback(() => {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void rootRef.current?.requestFullscreen?.().catch(() => undefined);
  }, []);
  // D4: « plein écran » said at the microphone: the button blinks FULLSCREEN_BLINK_MS (a click
  // is needed); `typedOrder`: the order comes from the text typed then sent (Entrée, a gesture)
  const [fsBlink, setFsBlink] = useState(false);
  const fsBlinkTimer = useRef(0);
  const typedOrder = useRef(false);
  const blinkFullscreen = () => {
    window.clearTimeout(fsBlinkTimer.current);
    setFsBlink(true);
    fsBlinkTimer.current = window.setTimeout(() => setFsBlink(false), FULLSCREEN_BLINK_MS);
  };
  useEffect(() => () => window.clearTimeout(fsBlinkTimer.current), []);

  // Panels and answer bar.
  const [panel, setPanel] = useState<"" | "settings" | "report" | "history">("");
  const [barOpen, setBarOpen] = useState(false);
  const [draft, setDraft] = useState("");
  // S13w: what the student says is never written in the bar (it only serves to type): kept
  // here, sent at the end of the speech, shown in the history only
  const [voiced, setVoiced] = useState("");
  const pending = draft.trim() || voiced.trim();
  // S13w: the fixed sequence after a cut (cutflow.ts): one state, one answer at a time
  const [cutFlow] = useState(() => new CutFlow());
  const [log, setLog] = useState<LogEntry[]>([]);
  const [answered, setAnswered] = useState<Record<string, string>>({});
  const [hints, setHints] = useState<Record<string, number>>({});
  const stopped = status !== "playing" && status !== "loading";
  const step = scenario.steps[seg.step];
  const question = p.waiting ? step.question ?? null : null;
  // The bar opens at each pause; outside a question it can be closed until the board plays again.
  const [barClosed, setBarClosed] = useState(false);
  const [wasStopped, setWasStopped] = useState(stopped);
  if (wasStopped !== stopped) {
    setWasStopped(stopped);
    if (!stopped) setBarClosed(false);
  }
  // S12: in Exposé the question box does not open the bar (the answer follows at once)
  const exposeQuestion = live?.mode === "expose" && !!question;
  const barShown = started && (barOpen || (!exposeQuestion && stopped && (!barClosed || !!question)));
  // The board shrinks (16:9, top, centred) so that the open bar sits under it, never over it.
  const [barEl, setBarEl] = useState<HTMLDivElement | null>(null);
  const [barH, setBarH] = useState(0);
  useEffect(() => {
    if (!barEl) return;
    const ro = new ResizeObserver(() => setBarH(barEl.offsetHeight));
    ro.observe(barEl);
    return () => ro.disconnect();
  }, [barEl]);
  // S11h: in full screen the bar floats over the paper: the camera keeps the text above it
  // R23: and, while a question of the step waits for its answer, Gribou's bubble just above the
  // bar (« Hop ! Une question pour toi. »): the « À toi » box ends above it
  const bubblePx = settings.subtitles && question ? subtitlePx(Math.min(frameW, (screen[1] * 16) / 9) * (compact ? 1 : SUBTITLE_SHARE)) : 0;
  // MOB1: upright, the bar covers the band of the controls; only what passes it counts
  const extra = cahier && barShown ? (portrait ? Math.max(0, barH + 16 - Math.max(footH, 96)) : barRoom(barH, compact, bubblePx)) : 0;
  if (extra !== barExtra) setBarExtra(extra);

  // S08k2, lesson « au fil »: each step that starts playing asks for the next one; what the
  // student does goes with the next calls; « J'ai une question » asks for a mini-step
  const hooks = useRef(live);
  useEffect(() => {
    hooks.current = live;
  });
  // C3: each change of what the student erased (a new board revision) is told to the loader
  useEffect(() => {
    hooks.current?.onEdits?.(edits.wiped);
  }, [edits.wiped]);
  const [asking, setAsking] = useState(false);
  // S13e: the next step asked only when ≈ 15 s are left to play in this one (lib/lesson/ahead.ts)
  const nearEnd = started && !!seg.stepId && askNextNow(leftInStep(lesson, pos.seg, pos.t), testSpeed ?? settings.speed);
  useEffect(() => {
    if (nearEnd) hooks.current?.onStepNearEnd?.(seg.stepId);
  }, [nearEnd, seg.stepId]);
  useEffect(() => {
    if (started && seg.stepId) hooks.current?.onStepStart?.(seg.stepId);
    // S13d: the tutor changed during the lesson: its voice is heard from this step on
    const id = newTutor.current;
    if (started && id !== null) {
      newTutor.current = null;
      void fetchTutors().then((list) => {
        const name = list?.tutors.find((t) => t.id === id)?.name;
        if (name) showNotice(`Voici ${name}`);
      });
    }
  }, [started, seg.stepId]);
  // S11e: one voice at a time: a relance is said in full before the lesson plays on
  const say = (s: Situation): Promise<void> =>
    Promise.resolve(hooks.current?.onRelance?.(s)).catch(() => undefined);
  // S12b: Gribou asks the questions (Interactif, setting on): opening phrase + question; S13h:
  // it reacts to the verdict (cached), then the tutor says the rest (never a second « Bravo »).
  // It joins the « À toi » box to ask, stays for the answer and its reaction, and goes back to
  // its corner as the tutor resumes. Off: the tutor asks and reacts (S12).
  const gribouOn = !!live?.onGribouAsk && gribouAsks(live?.mode, settings, scenario.header.niveau);
  // S13 / S13d (declared here: Gribou waits for them): an intervention in progress, and the step
  // in which the hand was raised (null: hand down)
  const [hand, setHand] = useState<"" | "waiting" | "open" | "answering" | "checking">("");
  const [handUp, setHandUp] = useState<string | null>(null);
  const handEnded = useRef(-Infinity); // R27: when the last intervention was closed
  const handWas = useRef("");
  useEffect(() => {
    if (handWas.current && !hand) handEnded.current = performance.now(); // Gribou lets the rest of the answer be said
    handWas.current = hand;
  }, [hand]);
  // Q7 (point 2): the rest of the lesson not ready (the player waits at the missing step, after
  // the opening): « Je prépare la prochaine étape… » at 2 s, a second at 8 s, never more; never
  // during an intervention (its own phrases), a stop card or the opening (S13s)
  const midWait = liveWaiting && !atOpening && !liveStop && !hand && !handUp;
  const midWaitNow = useRef(false);
  useEffect(() => {
    midWaitNow.current = midWait;
    if (!midWait) return;
    const phrases = new WaitPhrases();
    phrases.start(transitionDelays(), () => void Promise.resolve(live?.onRelance?.(TRANSITION)).catch(() => undefined), () => midWaitNow.current);
    return () => phrases.stop();
  }, [midWait]); // eslint-disable-line react-hooks/exhaustive-deps -- one series per wait
  const [handReply, setHandReply] = useState("");
  const [raisedAsk, setRaisedAsk] = useState(false); // S13d: « Tu as une question ? » waits for the student
  const [mood, setMood] = useState<Mood>("");
  const [gribouLine, setGribouLine] = useState<GribouLine | null>(null);
  const [tutorLine, setTutorLine] = useState<GribouLine | null>(null); // R31: its reaction to a choice
  const gribouAsked = useRef(new Set<string>());
  const [visit, setVisit] = useState<string | null>(null); // S13h: Gribou by the box of this step
  // S13i: Gribou cuts in as the tutor's last word before the « À toi » ends (no pause, no
  // passage through the plan between them); it stirs toward the box just before
  // S13o: never a question about the notebook while an annex page is open or being written:
  // it waits for the camera to be back on the notebook
  const mayAsk = mayAskNow({ on: gribouOn, started, playing: status === "playing", hand, handUp, onAnnex, annexPending });
  const cue = mayAsk
    ? gribouCue(seg, lesson[pos.seg + 1], pos.t, wordTimingsOf(seg)) : "";
  const gribouStep = (p.waiting || cue === "ask") && step.question && mayAskNow({ on: gribouOn, started, playing: true, hand, handUp, onAnnex, annexPending }) ? step.id : "";
  useEffect(() => {
    if (cue === "ask") markDelay("tutorEnd");
  }, [cue]);
  // R11 (feedback 72): the page « Ta question » opens at once and the board waits behind it;
  // once its mini-step is prepared, the lesson goes to it (never after the student's answer)
  // R18: a question answered on the page open: once its mini-step comes, the lesson (paused at
  // the end of the page) goes on to it, on the same page; it plays in its turn otherwise
  useEffect(() => {
    if (pageWait === null || hand) return;
    const segments = control.current?.segments() ?? [];
    const to = newestMini(segments);
    if (to < 0 || miniRank(segments[to].step) <= pageWait) return;
    setPageWait(null);
    if (to <= pos.seg || !p.stepPause) return;
    control.current?.seekTime(segments[to].start);
    window.setTimeout(() => setPlaying(true), 0);
  }, [pageWait, hand, lesson, p.stepPause]); // eslint-disable-line react-hooks/exhaustive-deps -- pos read when these change
  if (pageWait !== null && !onAnnex && !hand) setPageWait(null); // the page closed meanwhile
  const annexHeld = useRef(false);
  const annexJumped = useRef("");
  useEffect(() => {
    if (!annexPending) {
      if (annexHeld.current && !hand) setPlaying(true); // no page after all, or closed
      annexHeld.current = false;
      return;
    }
    if (hand) return; // the intervention runs: the lesson is paused already
    const segments = control.current?.segments() ?? [];
    const to = annexJump(segments, pos.seg);
    if (typeof to === "number") {
      if (annexJumped.current === segments[to].step) return; // once: it plays
      annexJumped.current = segments[to].step;
      annexHeld.current = false;
      if (to !== pos.seg || pos.t > 0) control.current?.seekTime(segments[to].start);
      window.setTimeout(() => setPlaying(true), 0);
      return;
    }
    if (to === "later") {
      if (annexHeld.current) setPlaying(true);
      annexHeld.current = false;
      return;
    }
    if (status === "playing") {
      annexHeld.current = true;
      setPlaying(false);
    }
  }, [annexPending, hand, lesson, status]); // eslint-disable-line react-hooks/exhaustive-deps -- pos read when these change
  // S13m: the start measured (?dev=1): the click on the form → the board, → the first content
  useEffect(() => markDelay("board", "click", "clickToBoard", true), []);
  const contentNow = started && status === "playing" && pos.seg < lesson.length && seg.step >= openingCount(scenario.steps);
  useEffect(() => {
    if (contentNow && gribouDelays.clickToContent === undefined) markDelay("content", "click", "clickToContent", true);
  }, [contentNow]);
  useEffect(() => {
    if (cue !== "stir" || !step.question || gribouAsked.current.has(step.id)) return;
    setVisit(step.id);
    setMood("ask");
  }, [cue, step.id, step.question]);
  // back to its corner when the question is left (answered and resumed, another step, a hand)
  const nearAsk = p.waiting || cue !== "" || (seg.kind === "ask" && seg.stepId === step.id);
  const visitHere = visit !== null && visit === step.id && nearAsk && !hand && handUp === null;
  useEffect(() => {
    if (visit !== null && !visitHere) setVisit(null); // eslint-disable-line react-hooks/set-state-in-effect -- follows the lesson
  }, [visit, visitHere]);
  // S13h: the question is made as soon as its step is there (not when Gribou starts asking)
  const gribouPrepared = useRef(new Set<string>());
  useEffect(() => {
    if (!gribouOn || !started) return;
    for (const st of scenario.steps) {
      if (!st.question || gribouPrepared.current.has(st.id)) continue;
      gribouPrepared.current.add(st.id);
      hooks.current?.onGribouPrepare?.(st.id);
    }
  }, [scenario.steps, gribouOn, started]);
  const lastSay = gribouStep ? lesson.filter((sg) => sg.stepId === gribouStep && sg.kind === "beat").pop()?.say ?? "" : "";
  const gribouQuiet = !!gribouStep && tutorAsked(lastSay, step.question?.ask ?? "");
  // R17 (feedback 89): where the lesson is, for Gribou while it asks (read when it goes on)
  const askAt = useRef({ segStep: "", segKind: "", waiting: false, cueAsk: false, decided: new Set<string>() as ReadonlySet<string>, answered: {} as Record<string, string>, busy: false });
  useEffect(() => {
    askAt.current = {
      segStep: seg?.stepId ?? "", segKind: seg?.kind ?? "", waiting: p.waiting, cueAsk: cue === "ask",
      decided: p.decided, answered, busy: !!hand || handUp !== null || onAnnex || !!annexPending,
    };
  });
  const stillAt = (stepId: string) => {
    const a = askAt.current;
    return atQuestion(stepId, { ...a, decided: a.decided.has(stepId), answered: a.answered[stepId] !== undefined });
  };
  const askTries = useRef(new Map<string, number>());
  const writtenAsk = useRef(""); // D3: the step whose question stays written in the bubble
  const [askNext, setAskNext] = useState(0); // a question cut: asked again
  useEffect(() => {
    if (!gribouStep || gribouAsked.current.has(gribouStep)) return;
    gribouAsked.current.add(gribouStep);
    setVisit(gribouStep);
    // S13zd: the tutor's last sentence already asked it: Gribou comes to the box and waits (it
    // will react to the answer), the question is never said twice
    if (gribouQuiet) return;
    setMood("ask"); // eslint-disable-line react-hooks/set-state-in-effect -- Gribou asks now
    // R17: a question asked late (the box already waits, asked again) waits for the voice
    // playing; one left meanwhile is never said; one cut while it still waits is asked again
    const asked = gribouStep;
    const tries = (askTries.current.get(asked) ?? 0) + 1;
    askTries.current.set(asked, tries);
    // R27 (retour 2 of 12/12): just after an intervention, the rest of the tutor's answer may
    // still be said (its first words were streamed): Gribou waits for it to end (`late`: the
    // floor), never cuts it to ask its question again
    const justAnswered = performance.now() - handEnded.current < HAND_TAIL_MS;
    const turn: GribouTurn = { still: () => stillAt(asked), late: tries > 1 || cue !== "ask" || justAnswered };
    void Promise.resolve(hooks.current?.onGribouAsk?.(asked, setGribouLine, turn)).catch(() => undefined).then((how) => {
      // D3: written (no sound): kept in the bubble until the answer (see `writtenAsk`)
      if (keepsWritten(how, stillAt(asked), false)) writtenAsk.current = asked;
      else setGribouLine(null);
      setMood((m) => (m === "ask" ? "" : m));
      const a = askAt.current;
      const pending = !a.decided.has(asked) && a.answered[asked] === undefined && (a.segStep === asked || a.busy);
      if (!askAgain(how, tries, pending)) return;
      gribouAsked.current.delete(asked);
      window.setTimeout(() => setAskNext((n) => n + 1), ASK_AGAIN_MS);
    });
  }, [gribouStep, gribouQuiet, askNext]); // eslint-disable-line react-hooks/exhaustive-deps -- cue read when Gribou starts
  // S13h: Gribou reacts (its face, a cached phrase), then goes back to its corner: the tutor resumes
  const react = async (v: Reaction): Promise<void> => {
    setMood(moodOf(v));
    await Promise.resolve(hooks.current?.onGribouReact?.(v, setGribouLine)).catch(() => undefined);
    setGribouLine(null);
    setVisit(null);
    window.setTimeout(() => setMood((m) => (m === "ask" ? m : "")), 600);
  };
  // S11e: after an answer, the lesson goes on by itself (not in step-by-step mode); a flow
  // started earlier stops as soon as the student does something else (`flow` changes)
  const flow = useRef(0);
  const latest = useRef<{ waiting: boolean; stepId: string; decide: (withSolution: boolean) => void }>({
    waiting: false, stepId: "", decide: () => undefined,
  });
  // R31: the tutor's reaction to a clicked choice: its text shown while it is said (or read),
  // then gone; the lesson goes on only after it (never with the first sentence of the next step)
  const tutorReact = async (s: Situation): Promise<void> => {
    const hook = hooks.current?.onChoiceReact;
    if (!hook) return say(s);
    await Promise.resolve(hook(s, setTutorLine)).catch(() => undefined);
    setTutorLine(null);
  };
  // R43 (trial of 15/12): the verdict on the question's card, kept on the board
  const [marks, setMarks] = useState<Record<string, AnswerMark>>({});
  const markCard = (stepId: string, m: AnswerMark | null) =>
    setMarks((r) => {
      if (m) return { ...r, [stepId]: m };
      const { [stepId]: _gone, ...rest } = r; // eslint-disable-line @typescript-eslint/no-unused-vars
      return rest;
    });
  const afterAnswer = (a: Answered, stepId: string) => {
    const id = ++flow.current;
    void runAfterAnswer(a, {
      shownAt: performance.now(),
      now: () => performance.now(),
      say,
      react: tutorReact,
      wait: (ms) => new Promise((r) => window.setTimeout(r, ms)),
      alive: () => flow.current === id && latest.current.waiting && latest.current.stepId === stepId,
      go: (withSolution) => latest.current.decide(withSolution),
      ready: (withSolution) => hooks.current?.onVerdict?.(stepId, withSolution),
      ...(gribouOn && gribouAsked.current.has(stepId) ? { gribou: react } : {}),
    });
  };
  const chosen = p.choices[seg.stepId];
  useEffect(() => {
    if (!chosen) return;
    const q = scenario.steps.find((s) => s.id === seg.stepId)?.question;
    const text = q?.choices?.[chosen.index] ?? String(chosen.index);
    hooks.current?.onEvent?.({ step: seg.stepId, kind: "reponse", text, correct: chosen.correct });
    if (!settings.stepMode) return afterAnswer({ kind: "qcm", correct: chosen.correct }, seg.stepId);
    const said = situationOf("qcm", chosen.correct);
    if (said) void tutorReact(said);
  }, [chosen]); // eslint-disable-line react-hooks/exhaustive-deps

  // S12: the answer judged (code, then the exchange model): a relance, then on, one more
  // try, a hint, or the solution
  const tries = useRef<Record<string, Tries>>({});
  const attempts = useRef<Record<string, number>>({});
  const [judging, setJudging] = useState(false);
  // D3: the written question goes once answered (being judged) or once the lesson left it;
  // checked at every render (where the lesson is: `askAt`), set once
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    const w = writtenAsk.current;
    if (!w || keepsWritten("ecrit", stillAt(w), judging)) return;
    writtenAsk.current = "";
    setGribouLine(null);
  });
  const [verdicts, setVerdicts] = useState<Record<string, VerdictPlan>>({});
  // R12 (point 78): a question typed in the answer box goes the way of any intervention
  const askTyped = useRef<(text: string) => boolean>(() => false);
  const questionOpen = useRef(false); // R13: see `answerAwaited`
  const judgeAnswer = (stepId: string, text: string, entry?: object) => {
    const id = ++flow.current;
    const attempt = (attempts.current[stepId] ?? 0) + 1;
    attempts.current[stepId] = attempt;
    setJudging(true);
    const failed: Judged = { type: "verdict", verdict: null };
    const asked = gribouOn && gribouAsked.current.has(stepId);
    const hintCount = scenario.steps.find((st) => st.id === stepId)?.question?.hints.length ?? 1;
    void Promise.resolve(hooks.current?.onJudge?.(stepId, text, attempt, asked, tries.current[stepId]?.faux ?? 0) ?? failed)
      .catch(() => failed)
      .then((j) => {
        setJudging(false);
        if (flow.current !== id) return; // the student did something else meanwhile
        if (j.type === "question") {
          // R12: never judged, no try counted; the question of the step stays awaited
          attempts.current[stepId] = attempt - 1;
          if (askTyped.current(text) && entry) setLog((l) => l.filter((e) => e !== entry));
          return;
        }
        const judged = planVerdict(j, tries.current[stepId] ?? NO_TRIES, hintCount);
        const plan = asked ? withGribou(judged, j.type === "verdict" ? j.verdict : null, j.type === "verdict" && !!j.sais_pas) : judged;
        if (!plan.gribou) setVisit(null); // not judged: no reaction, the tutor goes on
        tries.current[stepId] = plan.tries;
        setVerdicts((v) => ({ ...v, [stepId]: plan }));
        // R43: the verdict written on the card at once, the expected value once the question
        // is over; the lesson leaves the step VERDICT_READ_MS later at the earliest
        const q = scenario.steps.find((st) => st.id === stepId)?.question;
        const final = plan.next === "continue" || plan.next === "solution";
        markCard(stepId, q && (plan.ok !== null || final) ? answerMark(q, plan.ok, final) : null);
        const shownAt = performance.now();
        if (plan.message) setLog((l) => [...l, { seg: pos.seg, who: "tuteur", text: plan.message }]);
        const verdict = j.type === "verdict" && j.verdict ? j.verdict : undefined;
        hooks.current?.onEvent?.({ step: stepId, kind: "reponse", text, correct: plan.correct, ...(verdict ? { verdict } : {}) });
        if (final && plan.ok !== true) miss(stepId); // R48: its take-up closes the step
        if (plan.next === "continue" || plan.next === "solution") setAnswered((a) => ({ ...a, [stepId]: text }));
        void runVerdict(plan, {
          say,
          gribou: react,
          preload: (w) => hooks.current?.onPreload?.(w),
          play: (url) => Promise.resolve(hooks.current?.onSayUrl?.(url, plan.said || plan.message || "")).catch(() => undefined),
          wait: (ms) => new Promise((r) => window.setTimeout(r, ms)),
          alive: () => flow.current === id && latest.current.waiting && latest.current.stepId === stepId,
          hint: () => hint(true),
          go: (withSolution) => latest.current.decide(withSolution),
          ready: (withSolution) => hooks.current?.onVerdict?.(stepId, withSolution),
          shownAt,
          now: () => performance.now(),
        }, settings.stepMode);
      });
  };

  // S12, the microphone: the browser's recognition, else a recording sent to the API
  const [listening, setListening] = useState(false);
  const [micError, setMicError] = useState("");
  const mic = useRef<Listening | null>(null);
  // S13y: the tuning recording (?dev=1), the number of each recognition, our microphone track
  const endTuning = useRef(readEndTuning()); // SN4: the delays of the end of speech (tunable)
  const tape = useRef<MicRecorder | null>(null);
  const recN = useRef(0);
  const trackRef = useRef<() => unknown>(() => null);
  const sendRef = useRef<(text?: string, open?: boolean) => void>(() => undefined);
  // S13: what made the student interrupt, where the tutor stops; a voice that said nothing
  const handPlan = useRef<{ seg: number; plan: StopPlan | null; trigger: Trigger; cutAt?: number } | null>(null);
  const heardNothing = useRef<() => void>(() => undefined);
  const [micOk] = useState(() => micKind() !== "none");
  const listenOn = useRef(false); // S13d: the microphone is on (🎙️): it may listen
  const stopMic = () => {
    mic.current?.cancel();
    mic.current = null;
    setListening(false);
  };
  const goneAway = useRef<() => void>(() => undefined);
  useEffect(() => {
    // the page is left (not a tab hidden: S13zf): nothing goes on playing or listening
    goneAway.current = () => {
      p.setPlaying(false);
      felt.current?.stop();
      stopMic();
      hooks.current?.onGribouStop?.();
      hooks.current?.onAway?.();
    };
  });
  useEffect(() => {
    const off = onAway(() => goneAway.current());
    // S13zf: tab hidden: the lesson and its voice go on, the felt-pen noise is cut; back on the
    // tab: the noise comes back (its audio context resumed if the browser suspended it)
    const offVisible = onVisibility((hidden) => {
      setAway(hidden);
      // SN3 (decision of 08/12): the microphone is cut while the tab is hidden (the lesson goes
      // on); back on the tab it opens again and the recognition starts again by itself
      if (hidden) {
        stopMic();
        ear.current?.stop();
      }
      if (!hidden) felt.current?.unlock();
    });
    return () => {
      off();
      offVisible();
    };
  }, []);
  useEffect(() => () => {
    // S13e: unmounted (another page): nothing goes on playing or listening
    felt.current?.close();
    mic.current?.cancel();
    hooks.current?.onGribouStop?.();
    hooks.current?.onAway?.();
  }, []);
  const probing = useRef(false); // the recognition listens without the tutor stopped (S13j, S13q)
  // S13u: while the student speaks (words recognised, echo excluded) no voice plays: the floor is
  // the student's until SPEECH_END_MS without new words; journal in ?dev=1 (window.__griboardBarge)
  const talkTimer = useRef<number | undefined>(undefined);
  const heardRef = useRef<(words: string) => void>(() => undefined); // S13v: set below
  const studentTalks = (words: string) => {
    if (!words.trim()) return;
    floor.studentSpeaks(true);
    window.clearTimeout(talkTimer.current);
    talkTimer.current = window.setTimeout(() => floor.studentSpeaks(false), speechEndMs(words));
    heardRef.current(words);
  };
  const studentDone = () => {
    window.clearTimeout(talkTimer.current);
    floor.studentSpeaks(false);
  };
  useEffect(() => () => {
    window.clearTimeout(talkTimer.current);
    floor.studentSpeaks(false);
  }, []);
  const bargeLog = (what: string, detail = "") => {
    if (!devMode) return;
    const w = window as unknown as { __griboardBarge?: { t: number; what: string; detail: string }[] };
    const m = (window as unknown as { __griboardMic?: MicReading }).__griboardMic;
    const log = (w.__griboardBarge ??= []);
    // S13x: the last 200 events, each with the level and the threshold of that moment
    log.push({ t: Math.round(performance.now()), what, detail: `${detail}${m ? ` | rms=${m.rms.toFixed(4)} seuil=${m.threshold.toFixed(4)} tuteur=${m.tutorSpeaking ? 1 : 0}` : ""}` });
    if (log.length > 200) log.shift();
    tape.current?.event(what, detail);
    console.debug(`[barge] ${what}`, detail);
  };
  useEffect(() => {
    if (devMode) (window as unknown as { __griboardFlow?: unknown }).__griboardFlow = cutFlow.log;
  }, [devMode, cutFlow]);
  /** S13q: the continuous recognition gives way to any other use of the microphone. */
  const dropSentinel = () => {
    if (!probing.current || !mic.current) return;
    probing.current = false;
    mic.current.cancel();
    mic.current = null;
  };
  const micBusy = () => !!mic.current && !probing.current;
  const startMic = (keepPlaying = false, silenceMs?: number, open = false) => {
    dropSentinel();
    if (mic.current) {
      mic.current.stop(); // what was heard is kept
      return;
    }
    setMicError("");
    // the tutor (and the felt pen) are silent while the student speaks; S13: a voice heard, the
    // tutor first ends its sentence (lower)
    if (!keepPlaying) p.setPlaying(false);
    setListening(true);
    // S13y: the same echo filter as the cut (the correction of an answer, Gribou's reaction,
    // « C'est plus clair ? » heard back through the microphone are never the student's answer);
    // `open` (Space held, the microphone pressed): no filter
    const mine = open
      ? (t: string) => t.trim()
      : studentFilter(spokenLog, () => (answerWait.current ? "" : saidRef.current), (rest) => bargeLog("echo", rest), (rest) => answerWait.current && shortAnswer(spokenLog, rest));
    const n = ++recN.current;
    let over = false;
    const heard = listen({
      onText: (raw, provisional) => {
        tape.current?.heard(raw, n);
        const t = mine(raw);
        if (!t) return;
        if (provisional) oralTimes.heard(t); // Q1: the last provisional words (trace)
        markDelay("speechEnd"); // S13j: the last words heard ≈ the end of the speech
        studentTalks(t);
        setVoiced(t);
      },
      onDone: (raw) => {
        const t = mine(raw);
        over = true;
        mic.current = null;
        setListening(false);
        studentDone();
        setVoiced(t);
        if (!t.trim() && handPlan.current?.trigger === "voice") return heardNothing.current(); // S13: nothing said
        if (t.trim()) sendRef.current(t, open); // S13w: sent, never left in the bar
      },
      onError: (m) => {
        over = true;
        mic.current = null;
        setListening(false);
        studentDone();
        setMicError(m);
      },
      transcribe: (audio) => hooks.current?.onTranscribe?.(audio) ?? Promise.reject(new Error("no fallback")),
      autoSend: open ? false : settings.micAuto,
      silenceMs,
      track: trackRef.current(),
    });
    // S13y: a recognition that failed at once left a dead object here: nothing listened any more
    mic.current = over ? null : heard;
  };
  useEffect(() => () => mic.current?.cancel(), []);

  // S12, the raised hand; S13: any intervention (a character typed, a voice heard). The tutor
  // ends its sentence (or reaches a pause) within 2 s, else fades out; then the bar opens; the
  // answer is oral, on the board (a mini-step after the step) or a refocus; the lesson resumes
  // at the next sentence, or at the start of the sentence cut. S13d: a voice heard stops the
  // tutor at once (fade); the raised hand no longer interrupts (see `handUp`).
  const handNow = useRef<typeof hand>("");

  // R21: a question said during the opening is asked once the lesson is in its steps
  const keptAsk = useRef("");
  const keptSend = useRef<(text: string) => void>(() => undefined);
  useEffect(() => {
    if (!contentNow || !keptAsk.current || handNow.current) return;
    const text = keptAsk.current;
    keptAsk.current = "";
    keptSend.current(text);
  }, [contentNow, hand]); // the steps begun, the hand free
  const handTimer = useRef(0);
  const draftNow = useRef("");
  useEffect(() => {
    handNow.current = hand;
    draftNow.current = pending;
  }, [hand, pending]);
  const canHand = !!live?.onHand;
  const openHand = () => {
    if (handNow.current !== "" && handNow.current !== "waiting") return;
    window.clearTimeout(handTimer.current);
    p.setPlaying(false);
    voiceClock?.setVolume(1);
    setAsking(false);
    setHand("open");
    handNow.current = "open";
    setBarOpen(true);
    // S13d: one microphone: it listens when the student was asked (raised hand) or spoke
    const trigger = handPlan.current?.trigger;
    if (micOk && !micBusy() && listenOn.current && trigger === "raised") startMic();
  };
  const interrupt = (trigger: Trigger, typed = "", listenOn = true): boolean => {
    if (!canHand || handNow.current || p.waiting || !started) return false;
    unlockSound();
    cutFlow.cut(); // S13w: silence first
    if (typed) setDraft(typed);
    // S13j: a voice interrupts once words were recognised (`probe`): its microphone listens on;
    // no false-alarm wait any more
    if (trigger === "voice" && !mic.current && listenOn) startMic(true);
    if (status !== "playing") {
      handPlan.current = { seg: pos.seg, plan: null, trigger };
      openHand();
      return true;
    }
    // S13d: the student speaks: the tutor stops at once (a fade), and says the sentence again
    const plan = stopPoint(wordTimingsOf(seg), pos.t, trigger === "voice" ? 0 : undefined);
    handPlan.current = { seg: pos.seg, plan, trigger, cutAt: pos.t };
    setHand("waiting");
    handNow.current = "waiting";
    if (plan.kind === "silence") {
      openHand();
      return true;
    }
    if (plan.kind === "fondu") {
      voiceClock?.fadeOut(FADE_MS);
      handTimer.current = window.setTimeout(openHand, FADE_MS);
      return true;
    }
    if (trigger === "voice") voiceClock?.setVolume(HALF_VOLUME); // the student already speaks
    handTimer.current = window.setTimeout(() => {
      voiceClock?.fadeOut(FADE_MS);
      window.setTimeout(openHand, FADE_MS);
    }, HAND_FINISH_MS);
    return true;
  };
  const interruptRef = useRef(interrupt);
  const sendHandRef = useRef<(heard: string) => void>(() => undefined);
  const saidRef = useRef("");
  const settingsRef = useRef(settings);
  // S13zd: an answer to « À toi » is awaited (not in Exposé: the answer follows): the
  // recognition listens on, and the first word is the answer
  const answerAwaited = started && p.waiting && !!question && !exposeQuestion && !hand && !asking;
  // R13 (point 80): the question of the step open (« À toi » shown, not judged yet), whatever
  // the hand: an intervention that ends gives the bar back to « Ta réponse »
  const openNow = started && p.waiting && !!question && !exposeQuestion && answered[step.id] === undefined;
  const answerWait = useRef(false);
  useEffect(() => {
    answerWait.current = answerAwaited;
    questionOpen.current = openNow;
    settingsRef.current = settings;
    interruptRef.current = interrupt;
    saidRef.current = lesson[pos.seg]?.say ?? "";
  });
  // S13j: a voice heard (energy) starts the recognition without stopping the tutor; as soon as
  // it gives words that are not an echo of what the application just said, the intervention
  // goes (the tutor stops). Only echo heard, or nothing: nothing happens, nothing is shown.
  const sentinelFails = useRef(0);
  const [sentinelGen, setSentinelGen] = useState(0);
  const probe = () => {
    probing.current = true;
    // S13w: the echo is removed first (spoken.ts): what is the application's own voice, even
    // misheard, is never shown nor sent, and leaves no trace
    // S13zd: while an answer is awaited the tutor's sentence is long over: only what was said in
    // the last seconds may be an echo, and a word or two are not once the application is silent
    const fresh = studentFilter(
      spokenLog,
      () => (answerWait.current ? "" : saidRef.current),
      (rest) => bargeLog("echo", rest),
      (rest) => answerWait.current && shortAnswer(spokenLog, rest),
    );
    const n = ++recN.current;
    let over = false;
    let lastWords = 0; // O1: the end of the speech: the last words of the student heard
    const onText = (t: string, provisional?: boolean) => {
      tape.current?.heard(t, n);
      const words = fresh(t);
      if (provisional && words.trim()) oralTimes.heard(words); // Q1: the last provisional words
      // R28: the end of the speech is the last provisional words heard; the final transcript
      // comes after it (before, it reset the clock: `texte_final` was always ≈ 0 ms)
      if (words.trim() && (provisional || !lastWords)) lastWords = performance.now();
      if (!probing.current) {
        if (!words) return;
        markDelay("speechEnd");
        studentTalks(words);
        return setVoiced(words);
      }
      if (!words) return;
      if (answerWait.current) {
        // S13zd: « À toi »: the recognition already listens (opened on a voice heard, it missed
        // « 20 »): the first word is the answer, even alone (« vingt », « oui », « je sais pas »)
        if (!meaningful(words).length) return;
        bargeLog("answer", words);
        markDelay("speechEnd");
        probing.current = false;
        sentinelFails.current = 0;
        hooks.current?.onGribouStop?.(); // the student answers: Gribou stops
        studentTalks(words);
        setVoiced(words);
        setListening(true);
        return;
      }
      // S13zd: the first word that is not a word of the tutor cuts (it was 2 words, 3 over its
      // voice: 0.6–1 s); « euh », a cough: never
      if (!cutsTutor(words, [saidRef.current, ...spokenLog.recent()])) return bargeLog("wait", words);
      markDelay("speechEnd");
      probing.current = false;
      sentinelFails.current = 0;
      studentTalks(words); // S13u: every voice stops at once, and stays silent while he speaks
      // S13u: a voice during an answer cuts the answer: what he says now is the new question
      if (handNow.current === "answering") {
        bargeLog("cut answer", words);
        cutAnswerRef.current(words);
        setListening(true);
        return;
      }
      if (interruptRef.current("voice")) {
        bargeLog("cut", words);
        setVoiced(words);
        setListening(true);
      } else {
        bargeLog("refused", `hand=${handNow.current} waiting=${latest.current.waiting} ${words}`);
        mic.current?.cancel();
        mic.current = null;
        studentDone();
        setSentinelGen((n) => n + 1); // S13x: refused: the listening starts again (it stayed dead)
      }
    };
    const heard = listen({
      onText,
      onDone: (t, _auto, how) => {
        over = true;
        const was = probing.current;
        probing.current = false;
        mic.current = null;
        setListening(false);
        studentDone();
        // only echo, or nothing: the lesson simply went on (S13q: the listening starts again)
        const words = fresh(t);
        if (was) {
          // S13y: a sentence of the student that did not cut while he spoke (fewer than 3
          // words over the tutor's voice) is never thrown away: it cuts now, and is answered
          if (meaningful(words).length && answerWait.current) {
            bargeLog("answer late", words); // S13zd: the answer, never a question
            sentinelFails.current = 0;
            setVoiced(words);
            oralTimes.begin(lastWords || performance.now(), how); // O1: measured from here
            return sendRef.current(words);
          }
          if (meaningful(words).length) {
            const answering = handNow.current === "answering";
            if (answering) cutAnswerRef.current(words);
            if (answering || interruptRef.current("voice", "", false)) {
              bargeLog("cut late", words);
              sentinelFails.current = 0;
              oralTimes.begin(lastWords || performance.now(), how); // O1
              return sendHandRef.current(words);
            }
            bargeLog("refused", `hand=${handNow.current} waiting=${latest.current.waiting} ${words}`);
          }
          return setSentinelGen((n) => n + 1);
        }
        setVoiced(words);
        if (!words.trim()) return answerWait.current ? undefined : heardNothing.current();
        oralTimes.begin(lastWords || performance.now(), how); // O1: the end of the speech, then sent
        sendRef.current(words); // S13w: sent, never left in the bar
      },
      onError: () => {
        over = true;
        const was = probing.current;
        probing.current = false;
        mic.current = null;
        setListening(false);
        studentDone();
        bargeLog("recognition error", `probing=${was}`);
        if (was && ++sentinelFails.current <= SENTINEL_RETRIES) window.setTimeout(() => setSentinelGen((n) => n + 1), 1000);
      },
      transcribe: (audio) => hooks.current?.onTranscribe?.(audio) ?? Promise.reject(new Error("no fallback")),
      autoSend: true,
      silenceMs: SPEECH_END_MS,
      // S13x: longer when the sentence visibly goes on; S13zd: not for an answer (« je sais pas »)
      // SN4: adaptive (lib/lesson/endpoint.ts): shorter when the sentence is clearly over
      endMs: (heard, final) => speechEnd(heard, { final, answer: answerWait.current, tuning: endTuning.current }).ms,
      track: trackRef.current(),
      noFallback: true, // S13y: an error is retried, never a 60 s recording in its place
    });
    mic.current = over ? null : heard; // S13y: failed at once: not a dead object (see startMic)
  };
  // S13d: the raised hand does not interrupt: the step ends, then « Tu as une question ? »;
  // the ✋ stays raised until then (a second click lowers it)
  const raiseHand = () => {
    if (!canHand || !started) return;
    if (handUp !== null) return setHandUp(null);
    if (handNow.current) return;
    unlockSound();
    setHandUp(seg.stepId);
  };
  // A1: a click on the raised hand: three sends in one click (« J'ai pas compris », « Va plus
  // loin », « Un exemple ? »), each an intervention about what was just said (R16), or lower it
  const [handMenu, setHandMenu] = useState(false);
  const handWrap = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (!handMenu) return;
    const down = (e: PointerEvent) => {
      if (!handWrap.current?.contains(e.target as Node)) setHandMenu(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      setHandMenu(false);
      handWrap.current?.querySelector<HTMLElement>('[data-action="hand"]')?.focus();
    };
    document.addEventListener("pointerdown", down, true);
    document.addEventListener("keydown", key, true);
    return () => {
      document.removeEventListener("pointerdown", down, true);
      document.removeEventListener("keydown", key, true);
    };
  }, [handMenu]);
  const handClick = () => {
    if (handUp !== null) return setHandMenu((m) => !m);
    setHandMenu(false); // the menu of a hand raised before
    raiseHand();
  };
  const askRaised = () => {
    setHandUp(null);
    p.setPlaying(false);
    // the step is over: the next segment starts again from its beginning afterwards
    const start = control.current?.segments()[pos.seg]?.start;
    if (start !== undefined && pos.t > 0) control.current?.seekTime(start);
    handPlan.current = { seg: pos.seg, plan: null, trigger: "raised" };
    setHand("answering"); // nothing is sent while the tutor asks
    handNow.current = "answering";
    setBarOpen(true);
    setRaisedAsk(true);
    setHandReply("Tu as une question ?");
    void say("question").then(() => {
      setHandReply("");
      handNow.current = "";
      setHand("");
      openHand();
    });
  };
  useEffect(() => {
    if (handUp === null || handNow.current || cutting.current) return;
    if (seg.stepId !== handUp || p.waiting || p.ended) askRaised(); // eslint-disable-line react-hooks/set-state-in-effect -- the step ended: the tutor asks
  }, [handUp, seg.stepId, p.waiting, p.ended]); // eslint-disable-line react-hooks/exhaustive-deps -- the step ended
  useEffect(() => {
    const h = handPlan.current;
    if (hand === "waiting" && h?.plan && (pos.seg !== h.seg || pos.t >= h.plan.at)) openHand();
  }, [pos.seg, pos.t, hand]); // eslint-disable-line react-hooks/exhaustive-deps -- the sentence ended
  const closeHand = (resume = true, whereCut = false, toBoard = false) => {
    setQuickHand(null);
    oralTimes.finish(resume); // O1: the lesson resumes now (or waits): the times of the turn
    window.clearTimeout(handTimer.current);
    stopMic();
    hooks.current?.onForget?.(); // S13y: prepared from provisional words, never asked for: cancelled
    voiceClock?.setVolume(1);
    const was = handNow.current;
    const h = handPlan.current;
    handPlan.current = null;
    setHand("");
    handNow.current = "";
    setRaisedAsk(false);
    setBarOpen(false);
    setDraft("");
    setVoiced("");
    cutFlow.end(); // S13w: the only way back to the lesson
    awaiting.current = false;
    if (zoneBack.current) {
      // A2: the check at the end of an answer zone answered: back to the lesson (the sentence
      // cut said again); an answer on the board is written in the same zone (`pageWait`)
      zoneBack.current = false;
      if (resume && !toBoard) zoneResume.current();
      return;
    }
    if (!resume || was === "waiting") return; // still playing: the lesson simply goes on
    const start = h?.plan && !h.plan.resumeNext ? control.current?.segments()[h.seg]?.start : undefined;
    // S13r: the tutor's own voice taken for the student: it goes on where it was cut, never
    // from the start of the sentence again
    const segStart = control.current?.segments()[h?.seg ?? -1]?.start;
    // S13ze: answered on the board: the annex page plays at once, right after the segment cut;
    // the sentence cut is said again after the page (`backFromAnnex`), never before it
    const segments = control.current?.segments() ?? [];
    const turn = toBoard && h?.plan && segStart !== undefined ? detourFrom(segments, h.seg, segStart + h.plan.resumeAt) : null;
    if (turn) {
      detour.current = turn;
      control.current?.seekTime(segments[turn.first].start);
      window.setTimeout(() => p.setPlaying(true), 0);
    } else if (whereCut && h?.cutAt !== undefined && segStart !== undefined) {
      control.current?.seekTime(segStart + h.cutAt);
      window.setTimeout(() => p.setPlaying(true), 0);
    } else if (h?.plan && start !== undefined) {
      control.current?.seekTime(start + h.plan.resumeAt); // the start of the sentence cut
      window.setTimeout(() => p.setPlaying(true), 0);
    } else p.setPlaying(true);
  };
  /** R10 (feedback 65): the answer ended on a question: the lesson stays paused, the answer
   * box open (never closed by the idle delay), listening when the microphone is on. */
  const awaiting = useRef(false);
  // A1: the short answers proposed under the tutor's question (null: no question of the tutor)
  const [quickHand, setQuickHand] = useState<string[] | null>(null);
  const stopAwaiting = () => {
    awaiting.current = false;
  };
  const awaitReply = () => {
    oralTimes.finish(false); // O1: a question asked: the lesson waits
    window.clearTimeout(handTimer.current);
    hooks.current?.onForget?.();
    cutFlow.end();
    awaiting.current = true;
    handPlan.current = null;
    setHand("open");
    handNow.current = "open";
    setBarOpen(true);
    setDraft("");
    setVoiced("");
    if (micOk && listenOn.current && !micBusy()) startMic(false, SPEECH_END_MS);
  };
  /** R27 (DECISIONS 12/12, 1 h 15): the cross of an answer zone: the zone and what is written in
   * it go off the board (erased, never played again) and out of the copy of the lesson kept. */
  const [hiddenZones, setHiddenZones] = useState<ReadonlySet<string>>(() => new Set());
  const removeZone = (steps: string[]) => {
    const ids = zoneElements(elsNow.current, (k) => lesson[k]?.stepId ?? "", carriedNow.current, steps);
    const next = { ...editsNow.current, wiped: [...new Set([...editsNow.current.wiped, ...ids])] };
    editsNow.current = next;
    setEdits(next);
    setHiddenZones((z) => new Set([...z, ...steps]));
    p.forget(new Set(), steps);
    hooks.current?.onRemoveAnswer?.(steps);
  };
  /** R27 (feedback 7): the steps played again wait for a new answer: their answer, verdict,
   * tries and hints forgotten. */
  const forgetAnswers = (again: ReadonlySet<string>) => {
    const drop = <T,>(r: Record<string, T>): Record<string, T> => Object.fromEntries(Object.entries(r).filter(([id]) => !again.has(id)));
    setAnswered(drop);
    setHints(drop);
    setVerdicts(drop);
    setMarks(drop);
    tries.current = drop(tries.current);
    attempts.current = drop(attempts.current);
  };
  /** R10 (feedback 66): back to the step `stepId`, played from its start with the board as it
   * was before it (as the progress bar does); false when the lesson does not hold it. */
  const goBack = (stepId: string, record = true): boolean => {
    const i = scenario.steps.findIndex((s) => s.id === stepId);
    if (i < 0) return false;
    oralTimes.finish(true); // O1: the lesson resumes at that step
    // C3: the move joins the history: « annule » brings back to the step where we were
    const from = lesson[pos.seg]?.stepId;
    if (record && from && from !== stepId) boardHist.current = withNav(boardHist.current, editsNow.current, { kind: "back", from, to: stepId });
    closeHand(false);
    detour.current = null;
    setHaltAt(null);
    // C2 (corrects R10 (d)): what the student erased before that step stays erased
    const first = lesson.findIndex((sg) => sg.stepId === stepId);
    const start = first < 0 ? 0 : first;
    // R27 (DECISIONS 12/12, 1 h 15): the title, « Au programme » and what the interventions
    // wrote stay as they are; step N as first written (the mini-steps after it skipped); its
    // question (and those after it) waits for a new answer
    const stepOf = (k: number) => lesson[k]?.stepId ?? "";
    const keep = carryOnBack(elsNow.current, stepOf, start, editsNow.current.wiped, carriedNow.current);
    carriedNow.current = keep;
    setCarried(keep);
    const { again, skip } = stepsFrom(lesson, start);
    p.forget(again, skip);
    forgetAnswers(again);
    const kept = keptOnBack(editsNow.current, state.els, start);
    editsNow.current = kept;
    setEdits(kept);
    pointStop.current();
    p.goToStep(i);
    window.setTimeout(() => p.setPlaying(true), 0);
    return true;
  };
  /** C2: the board actions of an answer (and the elements it erases), carried out at the end of
   * the sentence said as one transaction; what was done is shown after it is, an action that
   * could not be done (here, or refused by the API) is said in one sentence. */
  const noteTimer = useRef(0);
  /** C3: the moves in the lesson undone or redone by « annule » / « rétablis »; true when the
   * lesson moved (the step where we were plays again from its start). */
  const doMoves = async (moves: readonly Move[]): Promise<boolean> => {
    let moved = false;
    for (const { nav, dir } of moves) {
      if (nav.kind === "back") moved = goBack(dir === "undo" ? nav.from : nav.to, false) || moved;
      else if (dir === "undo" && (await Promise.resolve(hooks.current?.onPlanBack?.(nav.from, nav.before)).catch(() => false))) {
        moved = goBack(nav.from, false) || moved;
      }
    }
    return moved;
  };
  /** C2: the actions carried out as one transaction (R19: a direct order too); what was done
   * shown after it is; the sentence of one that could not be done, and whether the lesson moved. */
  const applyActs = async (acts: BoardAct[]): Promise<{ failed: string; moved: boolean }> => {
    const done = runActs(editsNow.current, boardHist.current, acts, state.els);
    boardHist.current = done.history;
    if (done.edits !== editsNow.current) {
      editsNow.current = done.edits;
      setEdits(done.edits);
    }
    if (done.notes.length) {
      window.clearTimeout(noteTimer.current);
      setActNote(done.notes.join(" · "));
      noteTimer.current = window.setTimeout(() => setActNote(""), 2500);
    }
    done.ui.forEach(applyUi); // R19: a setting changed by a direct order, put back
    return { failed: done.failed, moved: done.moves.length ? await doMoves(done.moves) : false };
  };
  const doActs = async (r: HandReply, cut: () => boolean): Promise<boolean> => {
    // C3: a jump forward joins the history (« annule » brings back where we were)
    if (r.jump) boardHist.current = withNav(boardHist.current, editsNow.current, { kind: "ahead", ...r.jump });
    const acts: BoardAct[] = [...(r.erase ?? []).map((id) => ({ nom: "effacer" as const, cible: id })), ...(r.acts ?? [])];
    let moved = false;
    if (acts.length) {
      const done = await applyActs(acts);
      if (done.failed && !r.impossible) r = { ...r, impossible: { text: done.failed, voiceUrl: null } };
      moved = done.moved;
    }
    const no = r.impossible;
    if (!no?.text || cut()) return moved;
    setHandReply(no.text);
    if (no.voiceUrl) await Promise.resolve(hooks.current?.onSayUrl?.(no.voiceUrl, no.text)).catch(() => undefined);
    else await new Promise((res) => window.setTimeout(res, 1800));
    return moved;
  };
  /** R19: a setting put back (or again) by « remets » / « rétablis ». */
  const applyUi = (u: UiSet) => {
    if (u.name === "vitesse" && typeof u.value === "number") setSpeed(u.value);
    else if (u.name === "sous_titres") set("subtitles", !!u.value);
    else if (u.name === "plein_ecran" && !!u.value !== !!document.fullscreenElement) toggleFullscreen();
  };
  /** R25: the segments `from`..`to` played again (erased and written again with their voice,
   * where they are on the board), then back to where the lesson was. False: not possible. */
  const replayInPlace = (from: number, to: number): boolean => {
    const segments = control.current?.segments() ?? [];
    const here = segments[pos.seg];
    if (!segments[from] || !here || Number.isNaN(segments[from].start)) return false;
    detour.current = null;
    closeHand(false);
    if (to < pos.seg) {
      // written before the sentence being said: back there once it is written again
      redrawBack.current = { at: here.start + Math.max(0, pos.t), from, to };
      setHaltAt(to);
    } // else: written in the sentence being said: the lesson simply goes on from it
    control.current?.seekTime(segments[from].start);
    window.setTimeout(() => p.setPlaying(true), 0);
    return true;
  };
  /** R19 (DECISIONS 11/12 02 h 10): a simple order carried out by the code, without the model,
   * on the final words (or the text typed): the action first, then its confirmation in the
   * tutor's voice (a cached phrase); the API is told (no model); the action joins the history
   * (« remets » undoes it). The API cannot do it (a step not begun…): the tutor decides. */
  const runOrder = async (o: Order, text: string) => {
    const typed = typedOrder.current; // D4
    typedOrder.current = false;
    const h = handPlan.current;
    const t0 = orderClock();
    const delai = () => oralTimes.elapsed() ?? Math.round(orderClock() - t0);
    const beat = beatAt(h?.seg ?? pos.seg);
    // R25: « recommence la vallée »: the element named, played again in place; none on the
    // board: the step being played, from its start (asked to the API, as « recommence »)
    const segsNow = control.current?.segments() ?? [];
    const redraw = o.ordre === "redessiner" ? redrawTarget(state.els, editsNow.current.wiped, o.cible ?? "", (k) => segsNow[k]?.step ?? "") : null;
    const api = needsApi(o) || (o.ordre === "redessiner" && !redraw);
    hooks.current?.onForget?.(); // an answer prepared from provisional words: cancelled
    if (handNow.current === "waiting") {
      window.clearTimeout(handTimer.current);
      p.setPlaying(false);
    }
    setHand("answering");
    handNow.current = "answering";
    const gen = cutFlow.begin();
    cutFlow.to(gen, "reaction");
    const cut = () => !cutFlow.live(gen);
    window.dispatchEvent(new Event(STUDENT_ACTION)); // B0g: a word of the student is an action
    showHeard(text);
    setHandReply("");
    let answer: OrderAnswer | null = null;
    if (api) {
      answer = (await Promise.resolve(hooks.current?.onOrder?.(text, beat, delai(), false)).catch(() => null)) ?? { type: "error" };
      if (cut()) return;
      if (answer.type === "modele" || answer.type === "error") {
        // not for the code (a step not begun, a plan it does not hold): the tutor decides
        handNow.current = "open";
        return sendHand(text, false, undefined, false, undefined, false, false);
      }
    }
    setLog((l) => [...l, { seg: pos.seg, who: "eleve", text }]);
    const undone = o.ordre === "remettre" && lastOrder.current > 0 && orderClock() - lastOrder.current < UNDO_WINDOW_MS;
    // the action, now
    let impossible = answer?.impossible ?? "";
    let confirmKey = redraw || o.ordre !== "redessiner" ? CONFIRM[o.ordre] : CONFIRM.etape;
    let confirmText = redraw || o.ordre !== "redessiner" ? CONFIRM_TEXT[o.ordre] : CONFIRM_TEXT.etape;
    let acts: BoardAct[] = [];
    let hold = false;
    let repeat = false;
    const back = answer?.revenir;
    const speedTo = (to: number, none: string) => {
      const from = speedNow.current;
      if (to === from) return void (impossible = none);
      setSpeed(to);
      boardHist.current = withUi(boardHist.current, editsNow.current, { name: "vitesse", before: from, after: to });
    };
    if (o.ordre === "effacer_tableau") acts = [{ nom: "effacer_tout" }];
    else if (o.ordre === "effacer_schema") {
      const id = schemaId(state.els, editsNow.current.wiped);
      if (id) acts = [{ nom: "effacer", cible: id }];
      else impossible = "Je ne vois pas de schéma au tableau.";
    } else if (o.ordre === "remettre") acts = [{ nom: "annuler" }];
    else if (o.ordre === "ralentir") speedTo(slower(speedNow.current, SPEEDS), "Je vais déjà au plus lent.");
    else if (o.ordre === "accelerer") speedTo(faster(speedNow.current, SPEEDS), "Je vais déjà au plus vite.");
    else if (o.ordre === "pause") hold = true;
    else if (o.ordre === "repeter") repeat = true;
    else if (o.ordre === "sous_titres") {
      const want = o.valeur !== "non";
      if (settings.subtitles !== want) {
        set("subtitles", want);
        boardHist.current = withUi(boardHist.current, editsNow.current, { name: "sous_titres", before: settings.subtitles, after: want });
      }
    } else if (o.ordre === "plein_ecran") {
      const want = o.valeur !== "non";
      const isOn = !!document.fullscreenElement;
      if (!fsOk) impossible = "Le plein écran n'est pas disponible ici.";
      else if (fullscreenNeedsClick(want, isOn, typed)) {
        // D4: refused by the browser without a gesture: « Clique ici » and the button blinks
        confirmKey = FULLSCREEN_CLICK.key;
        confirmText = FULLSCREEN_CLICK.text;
        blinkFullscreen();
      } else if (want !== isOn) {
        toggleFullscreen();
        boardHist.current = withUi(boardHist.current, editsNow.current, { name: "plein_ecran", before: isOn, after: want });
      }
    }
    let moved = false;
    if (acts.length) {
      const res = await applyActs(acts);
      moved = res.moved;
      impossible = impossible || res.failed;
    }
    if (!api) void Promise.resolve(hooks.current?.onOrder?.(text, beat, delai(), undone)).catch(() => undefined);
    if (!impossible) lastOrder.current = orderClock();
    heardGone(!impossible);
    if (cut()) return;
    // the confirmation, in the tutor's voice (cached), or the sentence of what could not be done
    const phrase = impossible ? null : await Promise.resolve(hooks.current?.onConfirm?.(confirmKey)).catch(() => null);
    if (cut()) return;
    const said = impossible || phrase?.text || confirmText;
    oralTimes.note({ annonce: said }); // Q1: what the tutor said
    hooks.current?.onOrderDone?.(text, said);
    setHandReply(said);
    setLog((l) => [...l, { seg: pos.seg, who: "tuteur", text: said }]);
    if (phrase?.url) await Promise.resolve(hooks.current?.onSayUrl?.(phrase.url, said)).catch(() => undefined);
    else await new Promise((res) => window.setTimeout(res, impossible ? 1800 : 900));
    if (cut()) return;
    setHandReply("");
    handNow.current = "open";
    if (moved) return; // « remets » brought back where we were
    if (back && !impossible && goBack(back)) return;
    if (redraw && !impossible && replayInPlace(redraw.from, Math.min(redraw.to, Math.max(redraw.from, pos.seg)))) return;
    if (repeat && h) {
      // « répète »: the sentence being said, from its start
      closeHand(false);
      const start = control.current?.segments()[h.seg]?.start;
      if (start !== undefined) control.current?.seekTime(start);
      window.setTimeout(() => p.setPlaying(true), 0);
      return;
    }
    closeHand(!hold);
  };
  /** R33 (trial of 12/12 17 h 45): an order to move in the lesson cut before what it is about
   * (« retourne à l'étape »): « Quelle étape ? » (a cached phrase), then the box waits for the
   * reply, joined to the order (`completeOrder`, in `sendHand`). Never sent to the tutor as it
   * is, never the « Petite pause » card. */
  const openOrder = useRef("");
  const askStep = async (text: string) => {
    hooks.current?.onForget?.(); // an answer prepared from provisional words: cancelled
    if (handNow.current === "waiting") {
      window.clearTimeout(handTimer.current);
      p.setPlaying(false);
    }
    setHand("answering");
    handNow.current = "answering";
    const gen = cutFlow.begin();
    cutFlow.to(gen, "reaction");
    const cut = () => !cutFlow.live(gen);
    window.dispatchEvent(new Event(STUDENT_ACTION));
    showHeard(text);
    heardGone(false);
    setHandReply("");
    setLog((l) => [...l, { seg: pos.seg, who: "eleve", text }]);
    const phrase = await Promise.resolve(hooks.current?.onConfirm?.("quelle_etape")).catch(() => null);
    if (cut()) return;
    const said = phrase?.text || "Quelle étape ?";
    oralTimes.note({ annonce: said }); // Q1: what the tutor said
    setHandReply(said);
    setLog((l) => [...l, { seg: pos.seg, who: "tuteur", text: said }]);
    if (phrase?.url) await Promise.resolve(hooks.current?.onSayUrl?.(phrase.url, said)).catch(() => undefined);
    else await new Promise((res) => window.setTimeout(res, 900));
    if (cut()) return;
    openOrder.current = text;
    setHandReply("");
    handNow.current = "open";
    awaitReply(); // the box open, listening: his reply completes the order
  };
  /** S13: a voice heard but nothing recognised (or the tutor's own voice): the lesson goes on. */
  const falseAlarm = () => {
    if (handNow.current === "answering" || handNow.current === "checking") return;
    closeHand(true, true);
  };
  useEffect(() => {
    heardNothing.current = falseAlarm;
  });
  useEffect(() => {
    if (hand !== "open" || listening || pending || awaiting.current) return; // R10: a question waits
    const t = window.setTimeout(() => closeHand(), HAND_IDLE_MS);
    return () => window.clearTimeout(t);
  }, [hand, listening, pending]); // eslint-disable-line react-hooks/exhaustive-deps -- nothing said: on
  useEffect(() => () => window.clearTimeout(handTimer.current), []);
  // S13d: « C'est plus clair ? »: what the student answers (typed or said), "" when nothing
  const checkDone = useRef<((text: string) => void) | null>(null);
  const awaitCheck = (wait = CHECK_MS): Promise<string> =>
    new Promise((resolve) => {
      const t0 = Date.now();
      let timer = 0;
      const done = (text: string) => {
        if (checkDone.current !== done) return;
        checkDone.current = null;
        window.clearTimeout(timer);
        resolve(text);
      };
      checkDone.current = done;
      setHand("checking");
      handNow.current = "checking";
      setDraft("");
      setVoiced("");
      if (micOk && listenOn.current && !micBusy()) startMic(false, SPEECH_END_MS); // S13w: « oui » is enough
      const tick = () => {
        // the student is speaking or typing: a little longer
        const busy = !!draftNow.current.trim();
        if (busy && Date.now() - t0 < CHECK_MAX_MS) timer = window.setTimeout(tick, 500);
        else done("");
      };
      timer = window.setTimeout(tick, wait);
    });
  // S13u: each answer has its number; a voice that cuts it (see `probe`) bumps it: whatever the
  // cut answer still had to say (its sentences, « C'est plus clair ? », the way back) is dropped
  const asked = useRef<{ text: string; replied: boolean } | null>(null);
  const draftPrefix = useRef(""); // the first part of a question cut before any reply
  const cutAnswer = (words: string) => {
    cutFlow.cut(); // S13w: replaces the answer being said (never added to it)
    pointStop.current(); // S13v: nothing pointed at any more
    hooks.current?.onHush?.();
    window.clearTimeout(handTimer.current);
    // cut before any reply came: the student was not done, both parts make one question
    const before = asked.current && !asked.current.replied ? `${asked.current.text} ` : "";
    asked.current = null;
    setHandReply("");
    handPlan.current = { seg: pos.seg, plan: null, trigger: "voice" };
    setHand("open");
    handNow.current = "open";
    setBarOpen(true);
    setVoiced(before + words);
    draftPrefix.current = before;
  };
  const cutAnswerRef = useRef(cutAnswer);
  useEffect(() => {
    cutAnswerRef.current = cutAnswer;
  });
  // S13v: oral first: the camera on each element named by the answer, in order, while it is
  // said, a frame round it; both gone when the answer ends (or the student speaks over it)
  const pointAt = (ids: readonly string[], text: string) => {
    pointStop.current();
    const run = ++pointRun.current;
    const blocks = cahier ? pointedBlocks(ids, elsNow.current, cahier.blocks) : [];
    if (!blocks.length) return;
    const look = (b: (typeof blocks)[number]) => {
      if (run !== pointRun.current) return;
      setPointed([b.id]);
      const cy = b.box[1] + b.box[3] / 2;
      camera.look(screenView([0, Math.max(0, cy - VIEW_H / 2), VIEW_W, VIEW_H], screen, insets));
    };
    const timers = pointTimes(blocks.length, spokenMs(text)).map((at, i) => window.setTimeout(() => look(blocks[i]), at));
    pointStop.current = () => {
      timers.forEach((t) => window.clearTimeout(t));
      pointStop.current = () => undefined;
      if (run !== pointRun.current) return;
      pointRun.current++;
      setPointed([]);
      camera.backToLive();
    };
  };
  /** S13u: the first part of a question cut before any reply, joined to what is heard now. */
  const composed = (heard: string) => (draftPrefix.current && !heard.startsWith(draftPrefix.current) ? draftPrefix.current + heard : heard);
  // SN4: `shown`: what the history shows instead; `verify` (« Je saurais le refaire »): the
  // answer to the check question goes back to the tutor, who says if it is right
  // I1: what was really presented at segment `at` (sentences said, element being written, the
  // question awaited: « À toi », or the check « C'est plus clair ? » being answered)
  const checkAsked = useRef("");
  const presentedAt = (at: number): Presented =>
    ({
      ...presentedNow(lesson.slice(0, at + 1).map((sg) => sg.say), at, elsNow.current, checkAsked.current || (p.waiting ? step.question?.ask ?? "" : "")),
      // C2: the history of the board says what can be undone / redone (the actions offered)
      annulable: boardHist.current.past.length > 0,
      retablissable: boardHist.current.future.length > 0,
      // R18: the answer page open: a new answer on the board is written on it
      ...(onAnnex && pageOf.get(lesson[at]?.stepId ?? "") ? { page: lesson[at]?.stepId } : {}),
    });
  // I2: `back`, the transition of the answer whose check this replies to: said when the model
  // decides a silence that resumes (« oui » to « C'est plus clair ? »)
  // R12: `typedAsk`: a question typed in the answer box of « À toi » (pinned « Ta question »)
  // R19: `direct` false: never taken as a direct order (the API could not carry it out)
  // X1: the answer to the practice exercise offered, read by the API's code (set below)
  const practiceHand = useRef<(found: "oui" | "non" | "enonce", wish?: string) => void>(() => undefined);
  const sendHand = (heard: string, again = false, shown?: string, verify = false, back?: HandReply["back"], typedAsk = false, direct = true) => {
    const h = handPlan.current;
    const resuming = checkAsked.current === RESUME_QUESTION; // R18: the answer to « On reprend ? »
    const checking = !!checkAsked.current; // a check, « On reprend ? », the scale: an answer
    const presented = presentedAt(h?.seg ?? pos.seg);
    checkAsked.current = "";
    // R33: the reply to « Quelle étape ? » completes the order it was asked for
    const opened = openOrder.current;
    openOrder.current = "";
    const text = opened ? completeOrder(opened, composed(heard)) : composed(heard);
    draftPrefix.current = "";
    stopAwaiting();
    const said = lesson[h?.seg ?? pos.seg]?.say ?? "";
    oralTimes.note({ transcription: heard, nettoye: text }); // Q1: the trace (oral only)
    // S13i: the tutor's own voice, or Gribou's, or a relance said in the last 3 s
    if (h?.trigger === "voice" && (isEcho(text, said) || spokenLog.isEcho(text, said))) {
      oralTimes.note({ echo: true });
      return falseAlarm();
    }
    // R19: a simple order (the whole sentence), never the answer to a question or a check
    // R32 (trial of 12/12): « retourne à l'étape une » is never an answer: a going back to a
    // step is an order also after a check (« C'est plus clair ? ») or at a question
    const direct33 = direct && !again && !verify && !typedAsk && !!live?.onOrder;
    // R33: an order to move cut before what it is about: « Quelle étape ? » (asked once)
    if (direct33 && !opened && orderOpen(text)) {
      oralTimes.note({ ordre: "incomplet" }); // Q1
      return void askStep(text);
    }
    const found = direct33 ? matchOrder(text) : null;
    const goesBack = found?.ordre === "etape" || found?.ordre === "precedente";
    const order = found && (goesBack || (!checking && !(p.waiting && !!question && !asking))) ? found : null;
    if (order) {
      oralTimes.note({ ordre: order.ordre }); // Q1
      return void runOrder(order, text);
    }
    showHeard(text);
    if (handNow.current === "waiting") {
      window.clearTimeout(handTimer.current);
      p.setPlaying(false);
    }
    setHand("answering");
    handNow.current = "answering";
    const gen = cutFlow.begin();
    cutFlow.to(gen, "reaction");
    const cut = () => !cutFlow.live(gen); // S13u: the student spoke over this answer
    const mine = { text, replied: false };
    asked.current = mine;
    window.dispatchEvent(new Event(STUDENT_ACTION)); // B0g: a word of the student is an action (time counted)
    // B0g: a question, unless it is the answer to the question of the step (« 5 »), to a check
    // (`again`) or the confidence scale (`verify`): only questions are pinned « Ta question »
    // R2 (test of 10/12, point 33): a request of an action (« Attends, je note », « Tu peux
    // aller plus vite ? ») is never a question, whatever the path (answer box included)
    const ask = !verify && !again && (typedAsk || !(p.waiting && !!question && !asking)) && !actionRequest(text);
    const entry = { seg: pos.seg, who: "eleve" as const, text: shown ?? text, ...(ask ? { ask } : {}) };
    setLog((l) => [...l, entry]);
    markDelay("sent", "speechEnd", "speechToText", true);
    // I2: the sign of listening is not verbal: the board stays still, « Je t'écoute… » written,
    // Gribou leans an ear (`data-ecoute`); the first thing said is the answer itself
    setHandReply(LISTENING);
    // I2: a failure is a fault, said as such; the lesson waits, never resumes by itself
    const failed: HandReply = { text: HAND_FAULT, voiceUrl: null, hold: true };
    // V3: the speech path shows each sentence as it is said, and acts at the end of its sentence
    const speaking: HandLive = {
      said: (t) => {
        if (!cut()) setHandReply(t);
      },
      acts: async (a) => {
        if (!cut()) await applyActs(a);
      },
    };
    const answer = Promise.resolve(hooks.current?.onHand?.(text, said, beatAt(h?.seg ?? pos.seg), boardItems(elsNow.current), presented, speaking) ?? failed).catch(() => failed);
    // R18: « On reprend ? »: the tutor's decision, in 4 s; failed or late: the keywords decide
    // (a sentence they do not know waits for the decision: a question)
    const decided: Promise<HandReply> = !resuming ? answer : inTime(answer).then((r) => {
      if (r && r.text !== HAND_FAULT) return r;
      const k = resumeAnswer(text);
      if (k === "go") hooks.current?.closeAnnex?.(); // nothing more written for this page
      return k ? { text: "", voiceUrl: null, said: true, resume: k, ask: false } : (r ?? answer);
    });
    void decided
      .then(async (got) => {
        // R33 (DECISIONS 12/12 17 h 50): never a pause the student did not ask for
        const r = holdOnlyAsked(got, text);
        // R19: the sentence said leaves the bar 1.5 s after the action, 6 s when nothing was
        // done or the tutor did not understand
        heardGone(!r.unclear && r.text !== HAND_FAULT && !!(r.text || r.acts?.length || r.erase?.length || r.slower || r.faster || r.stepBack || r.jump || r.hold || r.resume));
        if (cut()) return;
        if (r.kept) {
          // R21: said during the opening: kept, then asked the usual way when step 1 starts (a
          // pause, the answer shown and said, then the lesson goes on); before, its answer was
          // dropped (only a voice said over the lesson)
          keptAsk.current = keptAsk.current ? `${keptAsk.current} ${text}` : text;
          if (ask) setLog((l) => l.filter((e) => e !== entry)); // pinned again when it is asked
          setHandReply("");
          handNow.current = "open";
          return closeHand(true, true);
        }
        if (r.practice) {
          // X1: « oui » / « non » to the practice exercise offered, read by the code (step 0)
          if (ask) setLog((l) => l.map((e) => (e === entry ? { ...e, ask: false } : e)));
          setHandReply("");
          handNow.current = "open";
          closeHand(false);
          return void practiceHand.current(r.practice, r.practiceWish ?? "");
        }
        if (resuming && (r.resume === "go" || r.resume === "hold")) {
          // R18: « oui » closes the page and the lesson goes on; « non » keeps it open, quiet
          if (ask) setLog((l) => l.map((e) => (e === entry ? { ...e, ask: false } : e)));
          setHandReply("");
          handNow.current = "open";
          closeHand(false);
          if (r.resume === "go") resumeRef.current();
          return;
        }
        // R2: the tutor's decision says it was not a question (an action, an answer): unpinned
        if (ask && r.ask === false) setLog((l) => l.map((e) => (e === entry ? { ...e, ask: false } : e)));
        // S13v: an oral answer about what is on the board: shown while it is said
        if (r.show?.length && r.forme !== "tableau" && r.forme !== "autrement") pointAt(r.show, r.text);
        mine.replied = true;
        cutFlow.to(gen, "answer");
        setLog((l) => [...l, { seg: pos.seg, who: "tuteur", text: r.text }]);
        // S13j: on the board (« tableau », « autrement »), the answer plays at once, right after
        // the beat being played (its cached sentence was said): no wait, no « je reprends »
        const board = r.forme === "tableau" || r.forme === "autrement";
        markDelay("answer", "speechEnd", "speechToAnswer", true);
        setHandReply(board ? r.text || "Je te le montre au tableau." : r.text);
        // R6 (point 52): asked aloud, the speed changes for this lesson only (never saved:
        // before, « ralentir » made every next lesson start at 0,75×)
        if (r.slower) setSpeed(slower(speedNow.current, SPEEDS));
        if (r.faster) setSpeed(faster(speedNow.current, SPEEDS));
        if (r.said) {
          if (r.text) await new Promise((res) => window.setTimeout(res, 300));
          if (cut()) return;
          if (!r.text && !r.hold && back?.text && cutFlow.to(gen, "back")) {
            setHandReply(back.text);
            if (back.voiceUrl) await Promise.resolve(hooks.current?.onSayUrl?.(back.voiceUrl, back.text)).catch(() => undefined);
            else await new Promise((res) => window.setTimeout(res, 1500));
            if (cut()) return;
          }
          if ((await doActs(r, cut)) || cut()) return; // C3: moved back where we were
          setHandReply("");
          handNow.current = "open";
          if (!r.hold && r.stepBack && goBack(r.stepBack)) return; // R10 (feedback 66)
          return closeHand(!r.hold, !r.text); // S13r: nothing said (an echo during the opening): where it was
        }
        oralTimes.mark("premiere_phrase"); // O1: the answer (its first sentence if not said yet)
        oralTimes.note({ annonce: r.text }); // Q1: what the tutor said
        if (r.voiceUrl) await Promise.resolve(hooks.current?.onSayUrl?.(r.voiceUrl, r.text)).catch(() => undefined);
        else if (!r.spoken) await new Promise((res) => window.setTimeout(res, board ? 800 : 2500)); // time to read it
        if (cut()) return;
        // C2: at the end of the sentence said, then shown as done; C3: moved back where we were
        if ((await doActs(r, cut)) || cut()) return;
        if (r.solution && latest.current.waiting) {
          // V3: « je sais pas » a second time: the answer explained, then the solution shown
          // (the lesson goes on from it, as « Voir la solution »)
          setHandReply("");
          handNow.current = "open";
          closeHand(false);
          latest.current.decide(true);
          return;
        }
        // R13 (point 80): the question of the step still open (« À toi »): no check awaited, no
        // box kept for the tutor's question: the bar is « Ta réponse » again (see below)
        const next = afterHand(questionOpen.current, { hold: r.hold, asks: r.asks, check: !!r.check });
        // S13d: the check: « non » (or another question) → one more short explanation
        if (next === "check" && !again && handNow.current === "answering" && cutFlow.to(gen, "check")) {
          setQuickHand(r.quick ?? []); // A1: quick answers under the check
          const answer = await awaitCheck();
          if ((handNow.current as string) !== "checking") return; // closed meanwhile
          if (answer) {
            // I2: the answer to the check goes to the model, with the question it replies to
            // (the question awaited of the state presented): it decides, never a keyword
            setHandReply("");
            checkAsked.current = r.check ?? "";
            return sendHand(answer, true, answer, verify, r.back);
          }
          if (answer) setLog((l) => [...l, { seg: pos.seg, who: "eleve", text: answer }]);
          setHand("answering");
          handNow.current = "answering";
        }
        pointStop.current(); // S13v: back on the lesson before « je reprends »
        if (holdsAfterCheck(next, r)) {
          // I2: the decision asks to wait (or failed): the answer said, the lesson stays paused
          setHandReply("");
          handNow.current = "open";
          if (awaitsAfterCheck(next, r)) {
            setQuickHand(r.quick ?? []); // A1: quick answers under the tutor's question
            return awaitReply(); // R10 (feedback 65): a question asked: the box stays open
          }
          return closeHand(false); // R13: « Ta réponse » again when the question of the step is open
        }
        // R10 (feedback 66): « recommence à l'étape 1 »: that step again from its start, the
        // board as it was before it (the step cut is not finished, its question not asked)
        if (r.stepBack && goBack(r.stepBack)) return;
        // S13d: the transition back to the lesson, then the sentence cut said again
        if (r.back?.text && !board && cutFlow.to(gen, "back")) {
          setHandReply(r.back.text);
          if (r.back.voiceUrl) await Promise.resolve(hooks.current?.onSayUrl?.(r.back.voiceUrl, r.back.text)).catch(() => undefined);
          else await new Promise((res) => window.setTimeout(res, 1500));
        }
        if (cut()) return;
        setHandReply("");
        handNow.current = "open";
        // R18: answered on the page open: its next mini-step is written there, played once it comes
        if (board && onAnnex) setPageWait(miniRank(seg?.stepId ?? ""));
        closeHand(true, false, board);
      });
  };
  // R28 (retour 12): « Tu as besoin d'autre chose ? » before the board closes (live lessons):
  // « non » or 5 s of silence: the end; anything else: an intervention (the plan may go on)
  const endAsked = useRef(false);
  // R32 (R2 G4): asked again once after the tutor answered something else (no new plan), then
  // the end: before, the card « Tableau terminé » never came
  const endRounds = useRef(0);
  const endWaits = useRef(false); // an answer to « Tu as besoin d'autre chose ? » is being answered
  const askAnythingElse = () => {
    void (async () => {
      await say("autre_chose");
      const answer = await awaitCheck(END_SILENCE_MS);
      if (endAnswer(answer) === "fin") {
        closeHand(false);
        return void liveEnded?.();
      }
      const more = live?.onPractice ? practiceRequest(answer) : null; // R48: one more exercise asked
      if (more !== null) {
        closeHand(false);
        return void answerPractice("enonce", more);
      }
      checkAsked.current = END_QUESTION; // the decision knows what this answers
      endWaits.current = true;
      sendHand(answer, true, answer);
    })();
  };
  // X1 (DECISIONS 12/12 20 h 30): a practice exercise offered first, at the end of each board
  // (and again after each exercise, without a fixed limit): « oui » (voice, quick answer, click)
  // adds its steps to the plan and the lesson goes on; « non » or silence: « Tu as besoin
  // d'autre chose ? »; « arrête » / « c'est bon »: the end; anything else: an intervention
  // X1b (DECISIONS 12/12 23 h 25): « oui, mais plus difficile » is a yes, its wish sent with it;
  // « oui » in « J'écoute »: the lesson goes on in « Je participe » (told as a mode change, and
  // said by the tutor: X1c)
  // R48 (trial of 15/12, 17 h 40): "enonce": one more exercise asked in the student's words
  // (« donne-moi un exercice supplémentaire »): its statement alone, the student searches
  const answerPractice = async (found: "oui" | "non" | "enonce", wish = "") => {
    setQuickHand(null);
    const listening = live?.mode === "expose";
    // X1c (DECISIONS 13/12 0 h 45): in « J'écoute », the tutor says the turn (cached
    // `passe_participe`) before the statement: its steps are asked at once, shown once said
    let said: () => void = () => undefined;
    const announced = listening ? new Promise<void>((r) => (said = r)) : undefined;
    if (found !== "non" && (await Promise.resolve(live?.onPractice?.(wish, announced, found === "enonce")).catch(() => false))) {
      // R48 (C): the statement alone: once written, the student searches (`searching`)
      solo.current = found === "enonce" ? { done: new Set(), all: false } : null;
      if (listening) {
        showNotice(settingNotice("mode", "interactif"));
        await say("passe_participe");
      }
      said();
      p.setPlaying(true); // the lesson goes on with the exercise (played once its steps come)
      return;
    }
    said();
    if (!p.ended) return void p.setPlaying(true); // R48: asked during the last step, refused: the lesson goes on
    askAnythingElse();
  };
  useEffect(() => {
    practiceHand.current = (found, wish) => {
      endWaits.current = false; // answered: « autre chose » is asked by `answerPractice` only
      void answerPractice(found, wish);
    };
  });
  // R48 (2nd trial of 15/12, C): the exercise asked in the student's words is its statement
  // alone: once it is written the student searches. He asks for the correction of one question
  // (« corrige la question 1 ») or of the whole (« corrige tout ») by voice, typed, or with the
  // two quick answers under the board; each correction is written under the statement, then
  // the search goes on with what is left. Anything else he says is an intervention.
  const solo = useRef<{ done: Set<number>; all: boolean } | null>(null);
  const searchWaits = useRef(false); // an intervention during the search is being answered
  const titleOf = (id: string) => scenario.header.plan.find((x) => x.id === id)?.title ?? "";
  const soloCount = () => questionCount([...scenario.steps].reverse().find((st) => titleOf(st.id).endsWith(`: ${SOLO_TITLE}`)));
  const correct = async (question: number) => {
    const s = solo.current;
    if (s && (await Promise.resolve(live?.onCorrection?.(question)).catch(() => false))) {
      if (question === 0) s.all = true;
      else s.done.add(question);
      p.setPlaying(true); // the lesson goes on with the correction (played once its step comes)
      return;
    }
    solo.current = null;
    askAnythingElse();
  };
  const searching = () => {
    void (async () => {
      const count = soloCount();
      setQuickHand(count > 1 ? SEARCH_QUICK : SEARCH_QUICK.slice(1));
      const answer = await awaitCheck(SEARCH_WAIT_MS);
      setQuickHand(null);
      if (!answer.trim()) {
        solo.current = null;
        closeHand(false);
        return void liveEnded?.();
      }
      let found = correctionRequest(answer);
      if (found && "ask" in found) {
        if (count <= 1) found = { question: 0 };
        else {
          setQuickHand(Array.from({ length: count }, (_, k) => `Question ${k + 1}`));
          const which = questionNumber(await awaitCheck(WHICH_WAIT_MS));
          setQuickHand(null);
          if (!which || which > count) return searching();
          found = { question: which };
        }
      }
      if (found && "question" in found) {
        closeHand(false);
        return void correct(found.question > count ? 0 : found.question);
      }
      const more = practiceRequest(answer); // another exercise instead
      if (more !== null) {
        closeHand(false);
        return void answerPractice("enonce", more);
      }
      checkAsked.current = ""; // an answer, a question: the tutor answers, then the search goes on
      searchWaits.current = true;
      sendHand(answer, true, answer);
    })();
  };
  // R48 (A): on the « Au programme »: the last line ticked, « on a fini » said
  const closeProgramme = async () => {
    const moves = following && !!planView;
    const wait = (s: number) => new Promise<void>((r) => window.setTimeout(r, moves ? s * 1000 : 0));
    setEndStage(1);
    await wait(PASSAGE.go + PASSAGE.hold);
    setEndStage(2);
    await say("programme_fini");
    await wait(PASSAGE.tick + PASSAGE.settle);
    setEndStage(3);
  };
  const offerPractice = () => {
    void (async () => {
      await say("propose_exo");
      setQuickHand(PRACTICE_QUICK);
      const answer = await awaitCheck(END_SILENCE_MS);
      setQuickHand(null);
      const { found, wish } = practiceReply(answer); // X1b: « oui mais plus dur »: a yes
      const more = practiceRequest(answer); // R48: « un autre exercice »: its statement alone
      if (more !== null) {
        closeHand(false);
        return void answerPractice("enonce", more);
      }
      if (found === "fin") {
        closeHand(false);
        return void liveEnded?.();
      }
      if (found === "autre") {
        checkAsked.current = PRACTICE_QUESTION; // the decision knows what this answers
        endWaits.current = true;
        return void sendHand(answer, true, answer);
      }
      closeHand(false);
      void answerPractice(found, wish);
    })();
  };
  useEffect(() => {
    if (!started) return;
    if (!p.ended) {
      endAsked.current = false; // the lesson went on (a new plan): asked again at its end
      endRounds.current = 0;
      endWaits.current = false;
      searchWaits.current = false;
      setEndStage(0); // eslint-disable-line react-hooks/set-state-in-effect -- R48: the end comes again
      return;
    }
    if (!live) return;
    if (!hooks.current?.onRelance || endAsked.current) {
      setEndStage(3);
      return void liveEnded?.(); // S13k
    }
    endAsked.current = true;
    // R48 (C): the statement of the exercise asked is written: the student searches (again
    // after a correction, while a question is left)
    const s = solo.current;
    if (s && live?.onCorrection && !s.all && s.done.size < soloCount()) {
      setEndStage(3);
      return searching();
    }
    solo.current = null;
    void (async () => {
      // R48 (A): the programme first (camera, « on a fini », the last line ticked), never
      // after an exercise (its steps are no lines of the programme)
      const last = titleOf(scenario.steps[scenario.steps.length - 1]?.id ?? "");
      if (/^Entraînement\b/.test(last)) setEndStage(3);
      else await closeProgramme();
      if (live?.onPractice) offerPractice();
      else askAnythingElse();
    })();
  }, [started, p.ended]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when it ends
  useEffect(() => {
    if (hand === "" && searchWaits.current && p.ended) {
      searchWaits.current = false; // R48 (C): answered: the student searches on
      return searching();
    }
    if (hand !== "" || !endWaits.current || !p.ended) return;
    endWaits.current = false;
    if (endRounds.current >= 1) return void liveEnded?.();
    endRounds.current += 1;
    askAnythingElse();
  }, [hand]); // eslint-disable-line react-hooks/exhaustive-deps -- when the answer is over
  useEffect(() => {
    sendHandRef.current = (heard) => {
      typedOrder.current = false; // D4: said at the microphone
      return sendHand(heard);
    };
  });

  // S13b: « Explique-moi autrement » and the actions on a block: the tutor ends its sentence
  // (as for an intervention: ≤ 2 s, else a pause, else a fade), the mini-step is asked at once
  // and the lesson waits for it; the step being played is cut after its beat, the mini-step
  // plays then the lesson goes on where it was.
  const beatAt = (at: number): number | null => {
    const sg = control.current?.segments()[at];
    return sg && sg.kind === "beat" ? sg.index : null;
  };
  // S13v: an intervention (not an answer to « À toi » nor to « C'est plus clair ? »): prepared
  // from the provisional words
  useEffect(() => {
    heardRef.current = (words: string) => {
      if (p.waiting || handNow.current === "checking") return;
      // R19: a simple order is carried out on the final words, never prepared by the model
      if (live?.onOrder && matchOrder(composed(words))) return;
      const h = handPlan.current;
      hooks.current?.onHeard?.(composed(words), lesson[h?.seg ?? pos.seg]?.say ?? "", beatAt(h?.seg ?? pos.seg), boardItems(elsNow.current), presentedAt(h?.seg ?? pos.seg));
    };
  });
  const [cutNote, setCutNote] = useState("");
  const cutting = useRef<{ seg: number; plan: StopPlan | null; done: () => void } | null>(null);
  const cutIn = (run: (beat: number | null) => Promise<HandReply>, what: BlockAction | "autrement") => {
    if (cutting.current || handNow.current || p.waiting || !started) return;
    unlockSound();
    // S13v: a cached phrase at once (it takes the floor: the tutor stops), the API asked after
    markDelay("click");
    hooks.current?.onReact?.(what);
    setBarOpen(false);
    setAsking(false);
    const plan = status === "playing" ? stopPoint(wordTimingsOf(seg), pos.t) : null;
    const from = pos.seg;
    const stopped = new Promise<void>((resolve) => {
      const done = () => {
        if (cutting.current?.done !== done) return;
        cutting.current = { seg: from, plan, done: () => undefined };
        p.setPlaying(false);
        voiceClock?.setVolume(1);
        resolve();
      };
      cutting.current = { seg: from, plan, done };
      if (!plan || plan.kind === "silence") return done();
      if (plan.kind === "fondu") {
        voiceClock?.fadeOut(FADE_MS);
        window.setTimeout(done, FADE_MS);
        return;
      }
      window.setTimeout(() => {
        if (cutting.current?.done !== done) return; // the sentence ended
        voiceClock?.fadeOut(FADE_MS);
        window.setTimeout(done, FADE_MS);
      }, HAND_FINISH_MS);
    });
    setCutNote("Je finis ma phrase…");
    const failed: HandReply = { text: "Je n'ai pas pu préparer ça, on continue.", voiceUrl: null };
    const asked = stopped.then(() => {
      setCutNote("Je prépare…");
      return Promise.resolve(run(beatAt(from))).catch(() => failed);
    });
    void asked.then(async (r) => {
      if (r.text) {
        setCutNote(r.text);
        setLog((l) => [...l, { seg: from, who: "tuteur", text: r.text }]);
        if (r.voiceUrl) await Promise.resolve(hooks.current?.onSayUrl?.(r.voiceUrl, r.text)).catch(() => undefined);
        else if (!r.spoken) await new Promise((res) => window.setTimeout(res, 2500));
      }
      setCutNote("");
      cutting.current = null;
      voiceClock?.setVolume(1);
      const start = plan && !plan.resumeNext ? control.current?.segments()[from]?.start : undefined;
      if (plan && start !== undefined) {
        control.current?.seekTime(start + plan.resumeAt); // the start of the sentence cut
        window.setTimeout(() => p.setPlaying(true), 0);
      } else p.setPlaying(true);
    });
  };
  useEffect(() => {
    const c = cutting.current;
    if (c?.plan && (c.plan.kind === "fin" || c.plan.kind === "pause") && (pos.seg !== c.seg || pos.t >= c.plan.at)) c.done();
  }, [pos.seg, pos.t]);
  const canOther = !!live?.onOther;
  const explainOther = () => cutIn((beat) => hooks.current?.onOther?.(beat) ?? Promise.reject(new Error("off")), "autrement");
  const blockAction = (block: string, action: BlockAction) =>
    cutIn((beat) => {
      // V3: « Explique-moi ça » on the speech path: each sentence shown as it is said
      const speaking: HandLive = {
        said: (t) => setCutNote(t),
        // the board acts of a block's answer are not carried out (as the decision path of
        // /bloc, which had none); capturing `applyActs` here defeats the React Compiler
        acts: async () => undefined,
      };
      return hooks.current?.onBlock?.(block, action, beat, elementText(scenario.steps, block), speaking) ?? Promise.reject(new Error("off"));
    }, action);
  // S13b: no help on an answer awaited (« À toi » open), nor during an intervention
  const blockActions = blockBarOn({ live: !!live?.onBlock, started, waiting: p.waiting, hand, cutting: !!cutNote }) ? blockAction : undefined;

  // S13, continuous listening (on by default, 🎙️ cuts it): a voice detected locally interrupts.
  // S13d: the only microphone: during « À toi » what the student says is the answer (Gribou
  // stops), during an intervention what he says goes to the bar; it starts the recognition
  // (Firefox: a recording sent to the fallback) and its transcript is shown in the bar.
  const [listenOff, setListenOff] = useState(false); // refused or unavailable: the rest works
  const [listenNote, setListenNote] = useState(false);
  const watch = useRef<VoiceWatch | null>(null);
  useEffect(() => {
    // S13y: the recognition listens to our own track (echo cancellation), when the browser takes it
    trackRef.current = () => {
      if (window.localStorage.getItem(TRACK_KEY) === "0") return null;
      const tr = watch.current?.stream?.getAudioTracks?.()[0];
      return tr && tr.readyState === "live" ? tr : null;
    };
  }, []);
  // S13y: « Enregistrer 60 s » (?dev=1): see micRecord.ts
  const [recLeft, setRecLeft] = useState(0);
  const recordMic = () => {
    if (tape.current) return tape.current.stop();
    const t0 = Date.now();
    const tick = window.setInterval(() => setRecLeft(Math.max(1, Math.ceil((RECORD_MS - (Date.now() - t0)) / 1000))), 500);
    setRecLeft(RECORD_MS / 1000);
    tape.current = startMicRecording(watch.current?.stream ?? null, spokenLog, (rec) => {
      window.clearInterval(tick);
      tape.current = null;
      setRecLeft(0);
      (window as unknown as { __griboardRecording?: unknown }).__griboardRecording = rec;
      downloadRecording(rec);
    });
  };
  useEffect(() => () => tape.current?.stop(), []);
  const listenWanted = micAllowed(settings.listen && started && micOk && !listenOff && !remarking && (canHand || !!live?.onJudge), away);
  // MIC2: on iPhone the microphone opens only at a touch of 🎙️ (never by itself: no continuous
  // listening, no listening opened when the bar opens); there 🎙️ starts (and ends) a recording
  const [tapTalk, setTapTalk] = useState(false);
  useEffect(() => setTapTalk(!continuousListening()), []); // eslint-disable-line react-hooks/set-state-in-effect -- the device, after hydration
  useEffect(() => {
    listenOn.current = listenWanted && !tapTalk;
  }, [listenWanted, tapTalk]);
  /** MIC2 (iPhone): 🎙️ touched: the tutor stops, the recording starts (in the touch); touched
   * again while it records: what was said is sent. */
  const talkNow = () => {
    if (mic.current && !probing.current) return mic.current.stop();
    if (!micOk || !started || judging) return;
    unlockSound();
    if (handNow.current === "answering") cutAnswerRef.current("");
    else if (!handNow.current && !latest.current.waiting && canHand) interruptRef.current("hand", "", false);
    if (!micBusy()) startMic();
  };
  const micClick = () => (micHeld.current ? (micHeld.current = false) : tapTalk ? talkNow() : toggleListen());
  /** S13d: 🎙️ (pill or bar): on/off; turned on while the bar waits for the student, it listens. */
  const toggleListen = () => {
    if (listenOff) {
      // refused or unavailable before: asked again; the browser's recognition may still listen
      setListenOff(false);
      if (micOk && (barOpen || question || hand) && !micBusy()) startMic();
      return;
    }
    if (settings.listen) {
      stopMic();
      setSetting("listen", false);
      return;
    }
    setSetting("listen", true);
    if (micOk && (barOpen || question || hand) && !micBusy()) startMic();
  };
  const voiceHeard = () => {
    // SN3: shown at once, while the lesson plays (during « À toi » nothing is being written)
    if (status === "playing" && !handNow.current) ear.current?.heard();
    // S13q: the recognition already listens (it decides on the words): the tutor's voice only
    // goes lower while a voice is heard
    if (mic.current && probing.current) return duck();
    if (mic.current) return; // already listening
    const h = handNow.current;
    if (h === "open" || h === "checking") return startMic(); // the bar listens
    if (h || cutting.current) return;
    if (latest.current.waiting) {
      if (!question) return;
      hooks.current?.onGribouStop?.(); // the student answers: Gribou stops
      return startMic();
    }
    probe();
  };
  // S13y: Space held (or the microphone pressed) opens the listening with no echo filter and
  // no threshold; released, what was said is sent. The way out when the hands-free cut fails.
  const pttOn = useRef(false);
  const pttStart = () => {
    if (!micOk || !started || pttOn.current) return;
    unlockSound();
    dropSentinel();
    mic.current?.cancel();
    mic.current = null;
    if (handNow.current === "answering") cutAnswerRef.current("");
    else if (!handNow.current && !latest.current.waiting && canHand) interruptRef.current("voice", "", false);
    // not « a voice heard »: what is said now is never looked at as an echo
    if (handPlan.current?.trigger === "voice") handPlan.current = { ...handPlan.current, trigger: "hand" };
    pttOn.current = true;
    bargeLog("push to talk");
    startMic(false, undefined, true);
  };
  const pttEnd = () => {
    if (!pttOn.current) return;
    pttOn.current = false;
    bargeLog("push to talk: sent");
    mic.current?.stop(); // what was heard is sent (startMic, `open`)
  };
  const hold = useRef<{ timer: number; on: boolean } | null>(null);
  const holdStart = () => {
    if (hold.current) return;
    const h = { on: false, timer: 0 };
    h.timer = window.setTimeout(() => {
      h.on = true;
      pttStart();
    }, PTT_HOLD_MS);
    hold.current = h;
  };
  /** Released: true when it was a hold (sent), false for a short press (the usual action). */
  const holdEnd = (): boolean => {
    const h = hold.current;
    if (!h) return false;
    hold.current = null;
    window.clearTimeout(h.timer);
    if (h.on) pttEnd();
    return h.on;
  };
  const micHeld = useRef(false); // the click that follows a hold of the microphone does nothing
  const micHold = {
    onPointerDown: holdStart,
    onPointerUp: () => {
      micHeld.current = holdEnd();
    },
    onPointerLeave: () => void holdEnd(),
  };
  const [micLive, setMicLive] = useState(false); // S13q: the microphone is open (permission given)
  const duckTimer = useRef<number | undefined>(undefined);
  const duck = () => {
    if (!voiceClock || handNow.current) return;
    voiceClock.setVolume(HALF_VOLUME);
    window.clearTimeout(duckTimer.current);
    duckTimer.current = window.setTimeout(() => !handNow.current && voiceClock?.setVolume(1), DUCK_MS);
  };
  // R1: unmounted (another page): a key still held never opens the microphone afterwards, and
  // the volume is not set again on a voice that is gone
  useEffect(() => () => {
    window.clearTimeout(hold.current?.timer);
    hold.current = null;
    window.clearTimeout(duckTimer.current);
  }, []);
  // S13q, point 4 of S13o: the browser's recognition listens during the whole lesson while the
  // tutor speaks (it handles the echo itself), not only once our detector heard a voice above a
  // threshold raised by the tutor's voice: the student is heard while the tutor speaks
  const probeRef = useRef(probe);
  useEffect(() => {
    probeRef.current = probe;
  });
  // S13u: it also listens while an answer is said (« answering »): a voice then cuts the answer
  // R33 (trial of 12/12 17 h 45, turn 11): also while the lesson is paused: opened only on a
  // voice heard, the recognition missed the first word (« retourne à l'étape 3 » came as « à
  // l'étape 2 ou 3 »)
  const pausedIdle = status === "paused" && started && !p.waiting && !hand;
  const sentinelOn = listenWanted && micLive && micKind() === "speech" && ((status === "playing" && !hand) || pausedIdle || hand === "answering" || answerAwaited) && !judging && !listening;
  useEffect(() => {
    if (!sentinelOn) {
      dropSentinel();
      return;
    }
    if (!mic.current) probeRef.current();
    // S13x: the listening always starts again. It stayed dead after a cut refused or an answer
    // cancelled (the recognition dropped while this effect had nothing to run again), and for
    // good after SENTINEL_RETRIES errors: looked at every second (every 10 s once it fails)
    let n = 0;
    const id = window.setInterval(() => {
      n++;
      if (mic.current) return;
      if (sentinelFails.current > SENTINEL_RETRIES && n % 10) return;
      bargeLog("listen again");
      probeRef.current();
    }, 1000);
    return () => window.clearInterval(id);
  }, [sentinelOn, sentinelGen]); // eslint-disable-line react-hooks/exhaustive-deps -- the journal is not a dependency
  const voiceHeardRef = useRef(voiceHeard);
  useEffect(() => {
    voiceHeardRef.current = voiceHeard;
  });
  const [micRestarts, setMicRestarts] = useState(0);
  useEffect(() => {
    // MIC2: never on iPhone (an open microphone lowered the tutor's voice, or sent it to the earpiece)
    if (!listenWanted || !continuousListening() || typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) return;
    let gone = false;
    let w: VoiceWatch | null = null;
    if (!window.localStorage.getItem(HEARD_KEY)) {
      setListenNote(true); // eslint-disable-line react-hooks/set-state-in-effect -- said once, before the permission
      window.localStorage.setItem(HEARD_KEY, "1");
    }
    // S13d: the last reading stays readable in the console (window.__griboardMic): level,
    // threshold, AudioContext state, paused, voice — the panel /dev/micro shows them live
    const onLevel = (r: MicReading) => {
      tape.current?.level(r);
      (window as unknown as { __griboardMic?: MicReading & { voices: number } }).__griboardMic = {
        ...r, voices: ((window as unknown as { __griboardMic?: { voices: number } }).__griboardMic?.voices ?? 0) + (r.voice ? 1 : 0),
      };
    };
    const onLost = () => !gone && setMicRestarts((n) => n + 1); // S13p: opened again at once
    startVoiceWatch(() => voiceHeardRef.current(), { onLevel, speaking: () => spokenLog.speaking(), onLost, dev: devMode }).then(
      (got) => {
        if (gone) return got.stop();
        w = got;
        watch.current = got;
        setMicLive(true);
      },
      () => !gone && setListenOff(true),
    );
    return () => {
      gone = true;
      w?.stop();
      watch.current = null;
      setMicLive(false);
    };
  }, [listenWanted, micRestarts]); // eslint-disable-line react-hooks/exhaustive-deps -- devMode never changes
  useEffect(() => {
    if (!listenNote) return;
    const t = window.setTimeout(() => setListenNote(false), 12000); // P1: time to read the link
    return () => window.clearTimeout(t);
  }, [listenNote]);
  // S13i: the tutor's sentence joins the log of what the application says (echo of any voice)
  const tutorSays = status === "playing" && settings.voice ? lesson[pos.seg]?.say ?? "" : "";
  useEffect(() => (tutorSays ? spokenLog.start(tutorSays) : undefined), [tutorSays, pos.seg]);
  useEffect(() => {
    watch.current?.setTutorSpeaking(status === "playing");
    // S13d: paused while the recognition listens, a verdict is awaited, or the student types
    watch.current?.pause(listening || judging || (!!pending && !listening));
  });

  // A2 (DECISIONS 11/12 03 h 05): the end of an answer zone (the lesson stopped after its last
  // mini-step). No more « On reprend ? » nor page to close: the lesson goes on at once, or, when
  // the answer ended on a question to the student (« C'est plus clair ? », decided by the
  // tutor), it waits a little for his answer, which goes to the tutor's decision like the
  // answer to any check (R18's « On reprend ? » by the decision becomes this answer)
  const zoneEnd = p.stepPause && onAnnex && !hand && pageWait === null;
  const zoneChecked = useRef<ReadonlySet<string>>(new Set()); // asked once per mini-step
  /** S13ze: the annex page is over (or closed): the sentence cut is said again, to the end of
   * its segment (the player halts there, see the effect below). False: no sentence waits. */
  const backFromAnnex = (stepId: string | undefined): boolean => {
    const d = detour.current;
    if (!d || d.phase !== "annex" || !stepId || !pageMates(d.mini).includes(stepId)) return false;
    d.phase = "back";
    setHaltAt(d.seg);
    control.current?.seekTime(d.at);
    window.setTimeout(() => p.setPlaying(true), 0);
    return true;
  };
  // R25: the student went elsewhere during a replay in place: nothing to come back to
  useEffect(() => {
    const r = redrawBack.current;
    if (!r || (pos.seg >= r.from && pos.seg <= r.to)) return;
    redrawBack.current = null;
    setHaltAt(null);
  }, [pos.seg]);
  // the student went elsewhere meanwhile (progress bar, restart): no sentence waits any more
  useEffect(() => {
    const d = detour.current;
    if (!d || pos.seg === d.seg || (d.phase === "annex" && !!seg && pageMates(d.mini).includes(seg.stepId))) return;
    detour.current = null;
    setHaltAt(null);
  }, [pos.seg]); // eslint-disable-line react-hooks/exhaustive-deps -- only when the segment changes
  const sentenceBack = p.beatPause && haltAt !== null && pos.seg === haltAt;
  useEffect(() => {
    if (!sentenceBack) return;
    const back = redrawBack.current;
    if (back) {
      // R25: the element played again: back where the lesson was, and on
      redrawBack.current = null;
      setHaltAt(null);
      control.current?.seekTime(back.at);
      window.setTimeout(() => p.setPlaying(true), 0);
      return;
    }
    const d = detour.current;
    detour.current = null;
    setHaltAt(null); // the detour is over
    const segments = control.current?.segments() ?? [];
    const next = d ? afterDetour(segments, d) : null;
    if (!next) return p.resume();
    if ("to" in next) control.current?.seekTime(segments[next.to].start);
    else control.current?.seekEnd(next.end);
    window.setTimeout(() => p.setPlaying(true), 0);
  }, [sentenceBack]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when the sentence ends
  const resumeNow = () => {
    // S13zc: the page is over: the camera goes back to the notebook even when the lesson waits
    // for what follows, or ends again (a question after the end); never asked twice
    if (seg) {
      const mates = pageMates(seg.stepId); // R18: the whole page
      setClosedAnnex((c) => new Set([...c, ...mates]));
      closedRef.current = new Set([...closedRef.current, ...mates]);
    }
    if (backFromAnnex(seg?.stepId)) return;
    p.resume();
  };
  /** R49 (trial of 15/12): the way back from an answer zone is never sudden: the camera
   * glides back to where the lesson was (the zone closed), a short bridge from the voice cache
   * is said and shown (« Je reprends. On en était à : Le cœur. »), a pause, then the lesson. */
  const bridgeGen = useRef(0);
  const bridgeBack = async (stepId: string) => {
    if (!live || !started || !cahier) return zoneResume.current();
    const gen = ++bridgeGen.current;
    const at = pos.seg;
    const mates = pageMates(stepId);
    setClosedAnnex((c) => new Set([...c, ...mates])); // the camera glides back (useCamera)
    closedRef.current = new Set([...closedRef.current, ...mates]);
    const inZone = (id: string) => annexIds.has(id) || mates.includes(id);
    const target = bridgeTarget(lesson, at, detour.current?.seg ?? null, inZone);
    const phrase = await Promise.resolve(hooks.current?.onConfirm?.(BRIDGE)).catch(() => null);
    const gone = () => gen !== bridgeGen.current || (handNow.current !== "" && handNow.current !== "open");
    if (gone()) return;
    const line = bridgeLine(phrase?.text ?? "", bridgeTitle(scenario.header.plan, target));
    setHandReply(line);
    setLog((l) => [...l, { seg: at, who: "tuteur", text: line }]);
    if (phrase?.url) await Promise.resolve(hooks.current?.onSayUrl?.(phrase.url, phrase.text)).catch(() => undefined);
    else await new Promise((res) => window.setTimeout(res, 900));
    await new Promise((res) => window.setTimeout(res, BRIDGE_PAUSE_MS));
    if (gone()) return;
    setHandReply("");
    zoneResume.current();
  };
  const resumeRef = useRef(resumeNow);
  useEffect(() => {
    resumeRef.current = resumeNow;
    zoneResume.current = resumeNow;
    backRef.current = backFromAnnex;
  });
  useEffect(() => {
    if (!zoneEnd || !seg) return;
    const stepId = seg.stepId;
    if (zoneChecked.current.has(stepId)) return; // « non » to the check: the lesson stays paused
    zoneChecked.current = new Set(zoneChecked.current).add(stepId);
    if (!endsOnQuestion(lesson, stepId) || !live?.onHand || !started) return void window.setTimeout(() => void bridgeBack(stepId), 0);
    void (async () => {
      const answer = await awaitCheck();
      if (handNow.current !== "checking") return; // the student did something else meanwhile
      if (!answer) {
        // R49: a question asked to the student waits for his answer: the box stays open
        return awaitReply();
      }
      zoneBack.current = true;
      checkAsked.current = ZONE_CHECK;
      handPlan.current = { seg: pos.seg, plan: null, trigger: "hand" };
      sendHand(answer, true, answer);
    })();
  }, [zoneEnd]); // eslint-disable-line react-hooks/exhaustive-deps -- once at the end of each zone
  const send = (spoken?: string, open = false) => {
    const text = (spoken ?? draft).trim();
    if (!text) return;
    typedOrder.current = spoken === undefined; // D4: typed then sent (a gesture), or said
    // S13i: a transcript that repeats what the application just said (Gribou's question, a
    // relance, the tutor) is its own voice heard back: never the student's answer
    // S13zd: an answer awaited: the tutor's sentence is long over (« l'hypoténuse » answers a
    // question that says the word); a word or two said in the silence are never an echo
    const mayEcho = answerAwaited ? !shortAnswer(spokenLog, text) && spokenLog.isEcho(text) : spokenLog.isEcho(text, lesson[pos.seg]?.say ?? "");
    if (spoken !== undefined && !open && mayEcho) {
      stopMic();
      setVoiced("");
      if (hand === "open" && handPlan.current?.trigger === "voice") heardNothing.current(); // S13w: no trace
      return;
    }
    setDraft("");
    setVoiced("");
    setQuickHand(null);
    stopMic();
    if (hand === "checking" && checkDone.current) return checkDone.current(text); // S13d
    // R13 (point 80): the box kept open after an answer that asked something, while the question
    // of the step is still open: the text is an answer (or a question, R12), sent to `/reponse`
    if (hand === "open" && awaiting.current && questionOpen.current && live?.onJudge && !openOrder.current) {
      closeHand(false);
      const entry = { seg: pos.seg, who: "eleve" as const, text };
      setLog((l) => [...l, entry]);
      return judgeAnswer(step.id, text, entry);
    }
    if ((hand === "open" || hand === "waiting") && live?.onHand) return sendHand(text);
    if (asking && live?.onHand && started) {
      // S13b: « J'ai une question » goes the way of any intervention (oral, board, refocus)
      setAsking(false);
      handPlan.current = { seg: pos.seg, plan: null, trigger: "hand" };
      setHand("open");
      handNow.current = "open";
      return sendHand(text);
    }
    if (asking && live?.onAsk) {
      setAsking(false);
      setBarOpen(false);
      live.onAsk(text);
      setLog((l) => [
        ...l,
        { seg: pos.seg, who: "eleve", text, ask: true },
        { seg: pos.seg, who: "tuteur", text: "Je te réponds au tableau juste après cette étape." },
      ]);
      if (!question) p.setPlaying(true);
    } else if (question && live?.onJudge) {
      const entry = { seg: pos.seg, who: "eleve" as const, text };
      setLog((l) => [...l, entry]);
      judgeAnswer(step.id, text, entry);
    } else if (question) {
      setAnswered((a) => ({ ...a, [step.id]: text }));
      setLog((l) => [...l, { seg: pos.seg, who: "eleve", text }]);
      live?.onEvent?.({ step: step.id, kind: "reponse", text, correct: null }); // not judged
      // R43: not judged: the expected value on the card (a clicked choice has its chips)
      markCard(step.id, answerMark(question, null, true));
      if (!settings.stepMode) afterAnswer({ kind: "libre" }, step.id);
    } else if (live?.onHand && started) {
      // S13zc: a question typed in the bar shown at a pause (the end of an annex page, the end
      // of the lesson) goes the way of any intervention; before, it did nothing
      handPlan.current = { seg: pos.seg, plan: null, trigger: "hand" };
      setHand("open");
      handNow.current = "open";
      return sendHand(text);
    } else {
      setLog((l) => [
        ...l,
        { seg: pos.seg, who: "eleve", text },
        { seg: pos.seg, who: "tuteur", text: "Bientôt, je pourrai répondre à tes questions. Pour l'instant, continue la leçon." },
      ]);
    }
  };
  const hint = (quiet = false) => {
    if (!question) return;
    const k = hints[step.id] ?? 0;
    if (k >= question.hints.length) return;
    setHints((h) => ({ ...h, [step.id]: k + 1 }));
    setLog((l) => [...l, { seg: pos.seg, who: "tuteur", text: `Indice : ${question.hints[k]}` }]);
    live?.onEvent?.({ step: step.id, kind: "indice" });
    if (!quiet) live?.onRelance?.("indice");
  };
  const handSend = (text: string) => {
    setHandMenu(false);
    setHandUp(null);
    if (!canHand || !started || handNow.current) return;
    unlockSound();
    cutFlow.cut(); // S13w: silence first
    p.setPlaying(false);
    handPlan.current = { seg: pos.seg, plan: null, trigger: "hand" };
    setHand("open");
    handNow.current = "open";
    setBarOpen(true);
    sendHand(text, false, undefined, false, undefined, false, false); // never a direct order
  };
  useEffect(() => {
    keptSend.current = handSend; // R21
    sendRef.current = send;
    // R12: the question asked while the question of the step stays awaited (R11: the board
    // paused, a short answer, then the question of the step again, its choices still there)
    askTyped.current = (text) => {
      if (!live?.onHand || !started || hand) return false;
      handPlan.current = { seg: pos.seg, plan: null, trigger: "hand" };
      setHand("open");
      handNow.current = "open";
      sendHand(text, false, undefined, false, undefined, true);
      return true;
    };
  });
  const decideNow = (withSolution: boolean) => {
    flow.current++;
    stopMic();
    setBarOpen(false);
    setAsking(false);
    p.decide(step.id, withSolution, !!live?.onDecide);
    p.setPlaying(true);
    live?.onDecide?.(step.id, withSolution);
  };
  useEffect(() => {
    latest.current = { waiting: p.waiting, stepId: seg.stepId, decide: decideNow };
  });
  // S12, Exposé: the tutor does not stop to ask: the « À toi » box is played as a rhetorical
  // question followed by its answer (the solution), the student may still raise a hand
  const expose = live?.mode === "expose";
  useEffect(() => {
    if (expose && p.waiting && started && !settings.stepMode && !hand) latest.current.decide(true);
  }, [expose, p.waiting, seg.stepId, started, hand]); // eslint-disable-line react-hooks/exhaustive-deps
  const decide = (withSolution: boolean) => {
    // R27 (point 7, test of 12/12 2 h 14): the answer being judged, the lesson waits for its
    // reaction (verdict, Gribou, the tutor's sentence) before ticking the programme and going on
    if (judging) return;
    if (!withSolution) return decideNow(false);
    // « Voir la solution »: the relance is said, then the solution (one voice at a time)
    const id = ++flow.current;
    const stepId = step.id;
    void say("solution").then(() => {
      if (flow.current === id && latest.current.waiting && latest.current.stepId === stepId) latest.current.decide(true);
    });
  };
  /** "Je ne sais pas" (QCM): the first hint, then the solution; never counted as a mistake. */
  const dontKnow = () => {
    if (!question) return;
    const k = hints[step.id] ?? 0;
    const entry = { seg: pos.seg, who: "eleve" as const, text: "Je ne sais pas." };
    setLog((l) => [...l, entry]);
    // R33 (R2 G1): a live lesson: the button goes the way of « je sais pas » said or typed
    // (`/reponse`: one count, a new hint first, the answer the 2nd time; Gribou's neutral
    // reaction, never « Pas tout à fait »)
    if (live?.onJudge) return judgeAnswer(step.id, "Je ne sais pas.", entry);
    live?.onEvent?.({ step: step.id, kind: "ne_sais_pas" });
    miss(step.id); // R48
    if (k === 0 && question.hints.length > 0) {
      void say("ne_sais_pas"); // one phrase: the hint follows quietly
      hint(true);
    } else if (settings.stepMode) {
      const id = ++flow.current;
      const stepId = step.id;
      void say("ne_sais_pas").then(() => {
        if (flow.current === id && latest.current.stepId === stepId) latest.current.decide(true);
      });
    } else {
      markCard(step.id, answerMark(question, null, true)); // R43
      afterAnswer({ kind: "ne_sais_pas" }, step.id);
    }
  };

  // Phone in landscape: bars hidden while the board plays, shown again on a touch.
  const [touches, setTouches] = useState(0);
  const [awake, setAwake] = useState(false);
  useEffect(() => {
    if (!touches) return;
    const id = window.setTimeout(() => setAwake(false), CHROME_HIDE_MS);
    return () => window.clearTimeout(id);
  }, [touches]);
  // S11h: a gesture wakes the floating controls; QUIET_MS later they grow quieter again
  const quietTimer = useRef(0);
  const wake = () => {
    if (!awake) setAwake(true);
    window.clearTimeout(quietTimer.current);
    quietTimer.current = window.setTimeout(() => setAwake(false), QUIET_MS);
  };
  useEffect(() => () => window.clearTimeout(quietTimer.current), []);
  const calm = status === "playing" && !barOpen && !panel && !awake;
  // pages: the bars hide on a phone; S11h full screen: the pills only grow quieter (never gone)
  const chromeHidden = !cahier && compact && calm;
  const quiet = !!cahier && calm;
  // MOB2 (decision of Redouane, 19/12): on a phone (upright or sideways), PHONE_FADE_MS without
  // a touch while the lesson plays: the bars around the board at ≈ 30 %; a touch brings them
  // back; never while the answer bar waits, the keyboard is open, a menu or a window is open,
  // or the lesson is paused. Unchanged on a computer.
  const phoneUi = !!cahier && (portrait || compact);
  const [idle, setIdle] = useState(false);
  const idleTimer = useRef(0);
  const poke = useCallback(() => {
    setIdle(false);
    window.clearTimeout(idleTimer.current);
    idleTimer.current = window.setTimeout(() => setIdle(true), PHONE_FADE_MS);
  }, []);
  useEffect(() => {
    if (!phoneUi) return;
    idleTimer.current = window.setTimeout(() => setIdle(true), PHONE_FADE_MS); // the first wait
    return () => window.clearTimeout(idleTimer.current);
  }, [phoneUi]);
  const faded = phoneUi && idle && started && status !== "paused" && status !== "waiting" && status !== "ended" && !barOpen && !panel && !moreOpen && !planOpen && !askEnd && kb === 0;

  // S14f, focus mode: one button hides every pill and pin (board and subtitle only); Escape or
  // the same button brings them back. They come back by themselves while an answer is awaited
  // or a panel is open (the student must be able to answer).
  const [focus, setFocus] = useState(false);
  // SG2: while Gribou's tour runs, the lesson waits and every pill is shown
  const pauseForTour = useRef(() => p.setPlaying(false));
  useEffect(() => {
    pauseForTour.current = () => p.setPlaying(false);
  });
  const [touring, setTouring] = useState(false);
  useEffect(() => onVisiteRunning((running) => {
    setTouring(running);
    if (!running) return;
    pauseForTour.current();
    setFocus(false);
    setBarClosed(true); // the bar opened by the pause hides the field and the raised hand it shows
  }), []);
  const focused = focus && !!cahier && started && !p.ended && !barShown && !panel && !p.waiting && !liveStop;

  // S14f: the pins of the right margin, only where it is free (lib/lesson/pins.ts)
  const wide = useMedia(`(min-width: ${PIN_MIN_WIDTH}px)`);
  const pins = useMemo(
    () => (cahier && started ? shownPins(live?.statement, questionPin(log), wordPins(scenario.steps, lesson, pos.seg)) : []),
    [cahier, started, live?.statement, log, scenario.steps, lesson, pos.seg],
  );
  const pinsWanted = pins.length > 0 && wide && !compact && !focused && !onAnnex && !annexPending && !fullNotebook;
  const [marginOk, setMarginOk] = useState(false);
  const layoutEls = prepared.layout?.els;
  useEffect(() => {
    if (!pinsWanted || !layoutEls) return;
    // the camera moves without a render: the margin is looked at a few times a second
    const look = () => {
      const f = frameRef.current;
      if (!f) return;
      const strip = pinStrip(camera.view(), f.clientWidth, f.clientHeight);
      setMarginOk(marginFree(strip, drawnBoxes(elsNow.current, layoutEls)));
    };
    look();
    const t = window.setInterval(look, 400);
    return () => window.clearInterval(t);
  }, [pinsWanted, layoutEls]); // eslint-disable-line react-hooks/exhaustive-deps -- the camera and the frame are read live
  const goToPin = (at: number) => {
    setStarted(true);
    p.goTo(at);
    camera.backToLive();
  };


  // S11h: « Terminer la leçon » (top-right pill, pause card): nothing kept to take up again
  const finishLesson = () => {
    clearResume(window.localStorage, keptName);
    setStarted(true);
    setResume(null);
    p.finish();
  };
  // S13i: developer mode (?dev=1): the three delays of Gribou's cut-in, live
  const [devDelays, setDevDelays] = useState<string | null>(null);
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("dev") !== "1") return;
    const ms = (v?: number) => (v === undefined ? "–" : `${v} ms`);
    const t = window.setInterval(() => setDevDelays(
      `fin tuteur → Gribou ${ms(gribouDelays.tutorToGribou)} · fin Gribou → question ${ms(gribouDelays.entryToQuestion)} · réaction → tuteur ${ms(gribouDelays.reactionToTutor)}` +
      ` · fin de parole → texte ${ms(gribouDelays.speechToText)} · → 1re voix ${ms(gribouDelays.speechToVoice)} · → reformulation ${ms(gribouDelays.speechToRestated)} · → 1re phrase de la réponse ${ms(gribouDelays.speechToFirstAnswer)} · → réponse ${ms(gribouDelays.speechToAnswer)} · 1re phrase de Gribou ${ms(gribouDelays.firstGribou)}` +
      ` · démarrage : clic → tableau ${ms(gribouDelays.clickToBoard)} · → contenu ${ms(gribouDelays.clickToContent)}`,
    ), 500);
    return () => window.clearInterval(t);
  }, []);
  const gribouRef = useRef<HTMLDivElement>(null);
  useGribouVisit(gribouRef, cahier ? visit : null, reduced); // S13h: Gribou joins the « À toi » box
  // SG1: Gribou is hidden at rest; it comes for its questions and reactions, and on its own (a
  // peek between two sentences, a walk to an element shown, a pose while waiting, a loop traced)
  const writesFormula = [seg, seg.dur < 3 ? lesson[pos.seg + 1] : undefined].some((sg) => sg?.acts.some((a) => a.act.do === "draw" && a.act.el.type === "math"));
  const shownEl = state.els.find((e) => e.hl && e.hl.p < 1 && !seg.acts.some((a) => a.act.do === "draw" && a.act.el.id === e.id))?.id
    ?? (seg.acts.find((a) => a.act.do === "point" && pos.t >= a.t0 && pos.t <= a.t1 + 1)?.act as { id?: string } | undefined)?.id ?? pointed[0] ?? "";
  const tracing = state.marks.find((m) => (m.act.do === "circle" || m.act.do === "box") && m.p > 0 && m.p < 1)?.key ?? "";
  // G2: while the tutor's model decides how to answer (« Je t'écoute… »), Gribou thinks too
  const gribouListens = hand === "answering" && handReply === LISTENING;
  const gribouBusy = !!visit || mood !== "" || !!gribouLine || (!!hand && !gribouListens) || !!handUp || onAnnex || p.waiting;
  const gribouAct = useGribouActs(gribouRef, {
    level: settings.gribouVue, reduced, on: !!cahier && started && status === "playing" && !p.ended, busy: gribouBusy,
    seg: pos.seg, time: state.time, writesFormula, shown: shownEl, tracing, stepId: step.id,
    waiting: thinksNow({ preparing: !!visualizing && started, listening: gribouListens }),
  });
  const gribouBig = isBig(scenario.steps.findIndex((st) => st.id === visit));
  const play = () => {
    unlockSound();
    setStarted(true);
    setBarOpen(false);
    p.togglePlay();
  };
  // B0g (test of 10/12, point 20): step by step, « Suivant » (the arrow, Space, →)
  const goOn = () => {
    unlockSound();
    p.resume();
  };
  // The lesson always starts by itself (no « Lancer la leçon » button any more), except behind
  // the « Petite pause » card and while the loader holds it (`autoStart: false`: tutor card).
  const autoStart = live?.autoStart ?? true;
  useEffect(() => {
    if (autoStart && !started && !resume) void Promise.resolve().then(play);
  }, [autoStart]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when allowed
  // The browser blocks the sound before a first gesture: the board goes on (silent beats, their
  // estimated durations, the subtitle) and a small pill asks for a touch; the first click or key
  // anywhere unlocks the sound, which comes back with the next sentence.
  const [soundBlocked, setSoundBlocked] = useState(false);
  useEffect(() => voiceClock?.watchBlocked(setSoundBlocked), [voiceClock]);
  useEffect(() => {
    if (!started) return;
    const ua = (navigator as { userActivation?: { hasBeenActive?: boolean } }).userActivation;
    if (ua && !ua.hasBeenActive) setSoundBlocked(true); // eslint-disable-line react-hooks/set-state-in-effect -- read once, when the lesson starts
  }, [started]);
  const soundWanted = (settings.voice && !!live?.voices) || settings.felt > 0;
  const soundPill = started && soundBlocked && soundWanted;
  useEffect(() => {
    if (!soundPill) return;
    const unlock = () => {
      unlockSound();
      setSoundBlocked(false);
    };
    window.addEventListener("pointerdown", unlock, true);
    window.addEventListener("keydown", unlock, true);
    return () => {
      window.removeEventListener("pointerdown", unlock, true);
      window.removeEventListener("keydown", unlock, true);
    };
  }, [soundPill]); // eslint-disable-line react-hooks/exhaustive-deps -- the felt sound is read live

  // Keyboard shortcuts.
  const keyRef = useRef<(e: KeyboardEvent) => void>(() => undefined);
  const onKey = (e: KeyboardEvent) => {
    if (e.key === "Escape" && focus) {
      e.preventDefault();
      setFocus(false); // S14f
      return;
    }
    // cahier: keys move and zoom the notebook (a gesture of the student: "Suivez-moi")
    const move = cahier && !(e.target as HTMLElement | null)?.closest?.("input, textarea, select") ? panKey(e) : null;
    if (move) {
      e.preventDefault();
      const v = camera.view();
      if (move.zoom) camera.zoomAt(move.zoom, v[0] + v[2] / 2, v[1] + v[3] / 2, true);
      else camera.stepBy(move.dx * v[2], move.dy * v[3]);
      return;
    }
    const a = keyAction(e);
    const inField = !!(e.target as HTMLElement | null)?.closest?.("input, textarea, select");
    // S13y: Space held: push to talk; a short press plays / pauses as before (on release)
    if (a === "toggle" && micOk && started && (e.target as HTMLElement | null)?.tagName !== "BUTTON") {
      e.preventDefault();
      if (!e.repeat) holdStart();
      return;
    }
    if (!a && !inField && !barShown && e.key.length === 1 && /\p{L}|\d/u.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault();
      return interrupt("typed", e.key); // S13: a character typed: the tutor ends its sentence, the bar opens
    }
    if (!a) return;
    if (a === "toggle" && (e.target as HTMLElement | null)?.tagName === "BUTTON") return; // the button clicks itself
    e.preventDefault();
    // B0g (test of 10/12, point 20): step by step, Space and → go on to what follows
    if (status === "beat-end" && (a === "toggle" || a === "next")) goOn();
    else if (a === "toggle") play();
    else if (a === "prev") p.prev();
    else if (a === "next") p.next();
    else if (a === "fullscreen") toggleFullscreen();
    else if (a === "subtitles") set("subtitles", !settings.subtitles);
    else if (a === "hand") raiseHand();
  };
  const keyUpRef = useRef<(lost?: boolean) => void>(() => undefined);
  useEffect(() => {
    keyRef.current = onKey;
    keyUpRef.current = (lost = false) => {
      const held = !!hold.current;
      if (!holdEnd() && held && !lost) {
        if (status === "beat-end") goOn(); // B0g: step by step, Space goes on
        else play(); // a short press of Space
      }
    };
  });
  useEffect(() => {
    const on = (e: KeyboardEvent) => keyRef.current(e);
    const up = (e: KeyboardEvent) => (e.key === " " || e.key === "Spacebar") && keyUpRef.current();
    const blur = () => keyUpRef.current(true);
    window.addEventListener("keydown", on);
    window.addEventListener("keyup", up);
    window.addEventListener("blur", blur);
    return () => {
      window.removeEventListener("keydown", on);
      window.removeEventListener("keyup", up);
      window.removeEventListener("blur", blur);
    };
  }, []);

  // D2: after a jump by a click on the progress bar, « Revenir où j'étais » for 5 s brings back
  // the step and the time of before (the lesson holds them: nothing is asked again)
  const [jumpBack, setJumpBack] = useState<JumpBack | null>(null);
  useEffect(() => {
    if (!jumpBack) return;
    const timer = window.setTimeout(() => setJumpBack(null), jumpLeft(jumpBack));
    return () => window.clearTimeout(timer);
  }, [jumpBack]);
  const jumpTo = (i: number) => {
    const to = scenario.steps[i]?.id ?? "";
    const segments = control.current?.segments() ?? [];
    setJumpBack(jumpFrom(segments, pos.seg, pos.t, to, status === "playing"));
    p.goToStep(i);
  };
  const backFromJump = () => {
    const jump = jumpBack;
    setJumpBack(null);
    if (!jumpOffered(jump)) return;
    control.current?.seekTime(jump.at);
    if (jump.playing) window.setTimeout(() => p.setPlaying(true), 0);
  };

  // Progress by steps (weight: duration of the beats of each step, solutions left out).
  const progress = useMemo(() => {
    const total = scenario.steps.map(() => 0);
    lesson.forEach((sg) => {
      if (sg.kind === "beat") total[sg.step] += sg.dur;
    });
    return total;
  }, [scenario, lesson]);
  let done = 0;
  for (let j = 0; j < pos.seg; j++) if (lesson[j].step === seg.step && lesson[j].kind === "beat") done += lesson[j].dur;
  if (seg.kind === "beat") done += Math.min(pos.t, seg.dur);
  const stepShare = progress[seg.step] > 0 ? Math.min(1, done / progress[seg.step]) : 1;
  const planOf = (id: string) => scenario.header.plan.find((x) => x.id === id);

  // History: sentences said so far and the student's messages.
  const history = useMemo(() => {
    const out: { key: string; who: "tuteur" | "eleve"; text: string }[] = [];
    for (let j = 0; j <= pos.seg; j++) {
      const sg = lesson[j];
      const skipped = sg.kind === "transition" && !sg.dur; // S11f: a passage not played (free navigation)
      if (sg.say && !skipped && (sg.kind !== "solution" || p.shown.has(sg.stepId))) out.push({ key: `s${j}`, who: "tuteur", text: sg.say });
      log.forEach((l, k) => {
        if (l.seg === j) out.push({ key: `l${k}`, who: l.who, text: l.text });
      });
    }
    return out;
  }, [lesson, pos.seg, log, p.shown]);

  const result = p.choices[seg.stepId];
  // the stack follows the board one render late (reducer): only boards with a snapshot
  const pastBoards = stackBoards(stack).filter((b) => snapshots.has(b));
  // the tutor does not speak during a pause: no subtitle then
  const subtitleOn = settings.subtitles && started && status === "playing" && !p.waiting && !p.ended && !!seg.say
    && !unsaidOpening(seg.stepId, !!seg.audio, voiceOn && !!live?.voices); // S13zf: shown only if said
  // S11g2: the opening steps of a lesson au fil (lib/lesson/opening.ts) are not in the plan shown
  const lead = openingCount(scenario.steps);
  // S13d: the mini-steps (`q1`) and the rests of cut steps (`q1t`) are not steps of the plan
  // R48: nor is the method question the code added (asked at the start of the step it opens)
  const offPlan = offProgramme(scenario.header.plan);
  const inProgramme = (id: string) => !OPENING.has(id) && !isPiece(id) && !offPlan.has(id);
  const shownPlan = scenario.header.plan.filter((x) => inProgramme(x.id));
  const plan = cahier ? planStates(scenario, lesson, pos.seg, p.ended).filter((_, i) => inProgramme(scenario.header.plan[i].id)) : [];
  // R48: the beats at the head of a step that close the step before it (the take-up of a wrong
  // answer) are still that step: the label changes with the passage
  const closing = seg.kind === "beat" && seg.step > lead && seg.index < closingBeats(scenario.steps[seg.step]);
  const inPlan = planPlace(scenario.steps, closing ? seg.step - 1 : seg.step, lead, scenario.header.plan.map((x) => x.id), offPlan);
  const owner = scenario.steps[inPlan.owner] ?? step;
  const planDone = plan.filter((x) => x === "done").length;
  const [lastDone, setLastDone] = useState(planDone);
  if (lastDone !== planDone) {
    setLastDone(planDone);
    if (planDone > lastDone && started && !p.ended) setPlanFlash(true);
  }
  useEffect(() => {
    if (!planFlash) return;
    const id = window.setTimeout(() => setPlanFlash(false), 3000);
    return () => window.clearTimeout(id);
  }, [planFlash, planDone]);

  // S11h: the same controls sit in the top-right pill of a notebook, in the bottom bar of pages
  const speedSelect = (
    <select className="speed" value={p.speed} onChange={(e) => { const v = Number(e.target.value); setSpeed(v); if (SPEEDS.includes(v)) { set("speed", v); set("speedChosen", true); } }}
      aria-label="Vitesse" title="Vitesse">
      {[...new Set([...SPEEDS, p.speed])].sort((a, b) => a - b).map((s) => <option key={s} value={s}>{speedLabel(s)}</option>)}
    </select>
  );
  const subtitlesButton = (
    <button className="icon-btn secondary" onClick={() => set("subtitles", !settings.subtitles)} aria-pressed={settings.subtitles}
      aria-label="Sous-titres" title="Sous-titres (S)">CC</button>
  );
  const settingsButton = (
    <button className="icon-btn" onClick={() => setPanel(panel === "settings" ? "" : "settings")} aria-label="Réglages"
      aria-expanded={panel === "settings"} title="Réglages">⚙</button>
  );
  // S11h: a pause asked by the student (not a question, not a panel): a card in the middle
  // it steps aside while the student explores the notebook (« Suivez-moi » brings it back)
  // SG2: not over Gribou's tour; R6 (point 48): never while a question is opened or said
  const pauseCard = pauseCardShown({
    cahier: !!cahier, started, paused: status === "paused", follow: camera.follow, barOpen, panel: !!panel,
    waiting: !!p.waiting, stopped: !!liveStop, fullNotebook: !!fullNotebook, touring: !!touring, hand, asking, pending,
    busy: !!cutNote || !!annexPending || pageWait !== null, // R25: an answer of /bloc, /intervention awaited
  });

  // S11h: the subtitle is sized as in a 16:9 frame; C1: smaller on a wide notebook (mock-up)
  const subW = portrait ? frameW : cahier && screen[1] > 0 ? Math.min(frameW, (screen[1] * 16) / 9) * (compact ? 1 : SUBTITLE_SHARE) : frameW;

  // A1: the quick answers shown: those of the tutor's own question (a check, a question asked
  // in an answer), else those of the question of the step still open
  const quickHandOn = !!quickHand && (hand === "checking" || hand === "open");
  const quickRow = quickHandOn
    ? quickButtons({ proposed: quickHand })
    : answerAwaited && answered[step.id] === undefined && !result && question
      ? quickButtons({ choices: question.choices })
      : null;
  return (
    <div ref={rootRef} className="lesson" data-theme={theme} data-compact={compact ? "1" : "0"} data-portrait={portrait ? "1" : undefined} data-bar={barShown ? "1" : undefined}
      style={{ "--kb": `${kb}px`, "--foot-h": `${Math.max(footH, 96)}px`, "--sub-band": `${PORTRAIT_SUB_BAND}px`, "--top-h": `${topH}px` } as CSSProperties}
      data-bare={live?.bare ? "1" : undefined}
      data-layout={cahier ? "plein" : "pages"}
      data-chrome={chromeHidden ? "hidden" : quiet ? "quiet" : "shown"} data-focus={focused ? "1" : "0"} data-reduced={reduced ? "1" : "0"}
      data-fade={faded ? "1" : undefined}
      onPointerDown={() => {
        if (phoneUi) poke();
        if (cahier) return wake();
        if (!compact) return;
        setAwake(true);
        setTouches((n) => n + 1);
      }}
      onPointerMove={cahier ? (e) => e.pointerType === "mouse" && wake() : undefined}>
      <header ref={topRef} className="lesson-top" aria-label="Barre du haut">
        <div className="chrome-pill top-left" data-cover="">
        <Link className="icon-btn" href="/" aria-label="Retour à l'accueil" title="Retour">←</Link>
        <h1 className="lesson-title">{scenario.header.title}</h1>
        {cahier ? (
          // C1: the title and the step only (mock-up); the plan opens on a click on the step
          <div className="plan" data-open={planOpen ? "1" : "0"}>
            <button className="plan-head lesson-step" data-testid="step-label" onClick={() => setPlanOpen(!planOpen)} aria-expanded={planOpen}
              title="Voir le plan de résolution">
              {OPENING.has(step.id) ? "Introduction" : <>Étape {inPlan.n} sur {inPlan.total}{inPlan.mini ? " · Question" : ""}</>}
              <span className="plan-count">{planDone}/{plan.length}</span>
            </button>
            {planOpen && (
              <ol aria-label="Étapes du plan">
                {shownPlan.map((entry, i) => (
                  <li key={entry.id} data-plan={entry.id} data-state={plan[i]} aria-current={plan[i] === "current" ? "step" : undefined}>
                    <span className="plan-mark" aria-hidden="true">{plan[i] === "done" ? "✓" : plan[i] === "current" ? "●" : "○"}</span>
                    {entry.title}
                  </li>
                ))}
              </ol>
            )}
          </div>
        ) : (
          <span className="lesson-step" data-testid="step-label">
            {OPENING.has(step.id) ? "Introduction" : <>
              Étape {inPlan.n} sur {inPlan.total}
              <span className="label"> · {planOf(offPlan.get(owner.id) ?? owner.id)?.title ?? owner.id}{inPlan.mini ? " · Question" : ""}</span>
            </>}
          </span>
        )}
        </div>
        <span className="spacer" />
        <div className="chrome-pill top-right" data-cover="">
        {live && !cahier && <TimePill place="lesson" onOpen={() => p.setPlaying(false)} />}
        {live?.onMode && live.mode && (
          <div className="fil-mode" role="group" aria-label="Déroulé de la leçon">
            {(["interactif", "expose"] as const).map((m) => (
              <button key={m} className="text-btn" data-mode={m} aria-pressed={live.mode === m}
                onClick={() => {
                  if (live.mode === m) return;
                  live.onMode?.(m);
                  if (started) showNotice(settingNotice("mode", m));
                }} title={MODE_HINTS[m]}>{MODE_NAMES[m]}</button>
            ))}
          </div>
        )}
        {/* A1 (DECISIONS 11/12 03 h 05): no « Pas à pas » button any more: « Je participe » stops at
            each question; « chaque phrase attend Suivant » is in the settings only */}
        {cahier ? (
          <>
            {/* C1: a plain « 1× » (each click: the next speed), no browser list */}
            <button className="text-btn speed-btn" data-action="speed" aria-label={`Vitesse ${speedLabel(p.speed)}`} title="Vitesse (clic : vitesse suivante)"
              onClick={() => { const v = SPEEDS[(SPEEDS.indexOf(p.speed) + 1) % SPEEDS.length]; setSpeed(v); set("speed", v); set("speedChosen", true); }}>{speedLabel(p.speed)}</button>
            <TutorChip setting={settings.tutor} onClick={() => setPanel(panel === "settings" ? "" : "settings")} />
            {/* SG2: also on the finished board (to read it again, and for the guided tour) */}
            {started && (
              <button className="text-btn focus-toggle" data-action="focus" data-visite="focus" aria-pressed={focus} onClick={() => setFocus(true)}
                aria-label="Mode focus" title="Mode focus : le tableau et le sous-titre seulement (Échap pour revenir)">
                <span aria-hidden="true">⛶</span><span className="focus-label"> Focus</span></button>
            )}
            {started && !p.ended && (
              <button className="text-btn finish" data-action="end-lesson" onClick={() => (live?.confirmEnd ? setAskEnd(true) : finishLesson())}>Terminer<span className="label">&nbsp;la leçon</span></button>
            )}
            {/* R6 (test of 10/12, point 53): full screen in the top bar, never hidden in « … » */}
            {fsOk && (
              <button className="icon-btn fullscreen-btn" data-action="fullscreen" data-blink={fsBlink ? "1" : undefined} onClick={toggleFullscreen} aria-label={fs ? "Quitter le plein écran" : "Plein écran"}
                title={fs ? "Quitter le plein écran (F)" : "Plein écran (F)"} aria-pressed={fs}><span aria-hidden="true">{fs ? "⤡" : "⤢"}</span></button>
            )}
            <div className="more" ref={moreRef} data-open={moreOpen ? "1" : "0"}>
              <button className="icon-btn more-toggle" data-action="more" onClick={() => setMoreOpen(!moreOpen)} aria-expanded={moreOpen}
                aria-controls="lesson-more" aria-label="Plus de commandes" title="Plus de commandes">⋯</button>
              {/* always in the page (the time pill owns the window of the offers), shown on a click */}
              <div id="lesson-more" className="more-menu" role="group" aria-label="Plus de commandes" hidden={!moreOpen} data-testid="more-menu" data-visite="menu"
                onClick={(e) => { if ((e.target as HTMLElement).closest("[data-close]")) setMoreOpen(false); }}>
                <button className="more-item" data-action="voice" onClick={() => set("voice", !settings.voice)} aria-pressed={settings.voice}
                  aria-label={settings.voice ? "Couper la voix" : "Activer la voix"}>Son<span className="more-state">{settings.voice ? "activé" : "coupé"}</span></button>
                <button className="more-item" onClick={() => set("subtitles", !settings.subtitles)} aria-pressed={settings.subtitles}
                  aria-label="Sous-titres" title="Sous-titres (S)">Sous-titres<span className="more-state">{settings.subtitles ? "affichés" : "cachés"}</span></button>
                <button className="more-item" data-close onClick={() => setPanel(panel === "history" ? "" : "history")} aria-label="Historique"
                  aria-expanded={panel === "history"}>Historique</button>
                {/* B1: the board as an image or a PDF, made in the browser */}
                <BoardDownload className="more-item" testid="more-download" onOpen={() => setMoreOpen(false)} />
                <button className="more-item" data-close onClick={() => setPanel(panel === "report" ? "" : "report")} aria-label="Signaler un problème"
                  data-action="more-report" aria-expanded={panel === "report"}>Signaler un problème</button>
                <button className="more-item" data-close onClick={() => setPanel(panel === "settings" ? "" : "settings")} aria-label="Réglages"
                  aria-expanded={panel === "settings"}>Réglages</button>
                {canOther && (
                  <button className="more-item" data-close data-action="other" onClick={explainOther} disabled={p.waiting || !started || !!cutNote || !!hand}
                    aria-label="Explique-moi autrement">Explique-moi autrement</button>
                )}
                <button className="more-item" data-close data-action="skip" onClick={() => { setStarted(true); p.skip(); }} aria-label="Passer">Passer ce passage</button>
                {/* SG2: the guided tour by Gribou, again */}
                <button className="more-item" data-close data-action="visite" onClick={() => startVisite()}>Visite guidée</button>
                {live && <TimePill place="lesson" onOpen={() => p.setPlaying(false)} />}
              </div>
            </div>
          </>
        ) : (
          <>
            <button className="text-btn secondary" onClick={() => setPanel(panel === "history" ? "" : "history")} aria-label="Historique"
              aria-expanded={panel === "history"} title="Historique">🕘<span className="label"> Historique</span></button>
            <button className="text-btn secondary" onClick={() => setPanel(panel === "report" ? "" : "report")} aria-label="Signaler un problème"
              aria-expanded={panel === "report"} title="Signaler un problème">⚑<span className="label"> Signaler un problème</span></button>
            {fsOk && (
              <button className="icon-btn" data-blink={fsBlink ? "1" : undefined} onClick={toggleFullscreen} aria-label={fs ? "Quitter le plein écran" : "Plein écran"}
                title="Plein écran (F)" aria-pressed={fs}>⛶</button>
            )}
          </>
        )}
        </div>
      </header>

      {focused && (
        <button className="focus-exit" data-action="focus" aria-pressed="true" onClick={() => setFocus(false)}
          aria-label="Quitter le mode focus" title="Quitter le mode focus (Échap)">◎</button>
      )}
      {pinsWanted && marginOk && <Pins pins={pins} onGo={goToPin} />}
      <main className="lesson-stage" data-bar={barShown ? "1" : "0"}
        style={{ "--bar-h": `${barShown ? barH : 0}px` } as CSSProperties}>
        <div ref={frameRef} className="lesson-frame" data-board={state.board} data-status={status} data-started={started ? "1" : undefined} data-seg={pos.seg}
          data-step={seg.stepId} data-time={state.time.toFixed(3)} data-layout={cahier ? "cahier" : "pages"}
          data-follow={cahier ? (camera.follow ? "1" : "0") : undefined}
          data-plan-tucked={planTucked ? "1" : undefined}
          data-stack={stack.opened !== null ? "opened" : stack.unrolled ? "unrolled" : "rolled"}
          data-annex={onAnnex ? "1" : "0"}
          style={cahier ? { touchAction: "none" } : undefined}>
          {planTuckedCss && <style>{planTuckedCss}</style>}
          {fadedZonesCss && <style>{fadedZonesCss}</style>}
          {earOn && !listening && <span className="ear-chip" role="status" data-testid="ear-chip">Je t&apos;écoute…</span>}
          <Board prepared={prepared} state={boardState} theme={boardTheme} font={font} rough={settings.rough}
            openNotes={p.openNotes} onToggleNote={p.toggleNote} onChoice={p.onChoice} choices={p.choices} marks={marks}
            shifts={p.shifts} onShift={p.onShift} probe={p.probe} camera={cahier ? camera : undefined}
            pendingFigures={pendingFigures} figureMoves={cahier ? moves : undefined} reduced={reduced}
            onBlockAction={blockActions} links={live?.links} pointed={pointed} wiped={edits.wiped.length}
            inks={inks} zoom={cahier ? 1 : edits.size} hiddenAnnexes={hiddenZones} onRemoveAnnex={live ? removeZone : undefined} />
          {actNote && <span className="act-note" role="status" data-testid="act-note">{actNote}</span>}
          {heardLine && <span className="heard-line" data-testid="heard">« {heardLine} »</span>}

          {annexPending && (
            // A2: the answer is being written; the lesson waits (no page over the board)
            <div className="annex-pending" data-testid="annex-pending" role="status">
              <span className="annex-pending-title" style={{ fontFamily: `"${font.family}"` }}>{annexPending}</span>
              <span className="annex-thinking" aria-label="Le tuteur prépare sa réponse au tableau"><i /><i /><i /></span>
            </div>
          )}
          {cahier && (
            // A2: zoom of the board (40 to 100 %) and the whole board; the student's own view
            <div className="zoom-ctl" data-cover="" role="group" aria-label="Zoom du tableau" data-no-pan="">
              <button type="button" data-action="zoom-out" aria-label="Dézoomer" title="Dézoomer" onClick={() => zoomStep(-1)}>−</button>
              <button type="button" data-action="zoom-in" aria-label="Zoomer" title="Zoomer" onClick={() => zoomStep(1)}>+</button>
              <button type="button" data-action="overview" onClick={showOverview}>Vue d&apos;ensemble</button>
            </div>
          )}
          {cahier && !camera.follow && (
            <button className="follow-btn" data-cover="" data-action="follow" onClick={camera.backToLive} aria-label="Revenir à la leçon">
              ⤓ Revenir à la leçon
            </button>
          )}
          {visualizing && (
            <span className="visualizing" role="status" data-testid="visualizing">
              <span className="spinner" aria-hidden="true" /> Je prépare la suite…
            </span>
          )}

          {/* the old board shrinks into the corner */}
          {stack.shrinking !== null && snapshots.has(stack.shrinking) && (
            <div className="board-shrink" onAnimationEnd={() => dispatch({ type: "shrunk" })} aria-hidden="true">
              <Board prepared={prepared} state={snapshots.get(stack.shrinking)!} theme={boardTheme} font={font} rough={settings.rough}
                openNotes={new Set()} shifts={p.shifts} />
            </div>
          )}

          {pastBoards.length > 0 && stack.shrinking === null && settings.thumbnails && (
            <div className="stack" data-count={pastBoards.length}>
              {!stack.unrolled ? (
                <button className="stack-top" onClick={() => dispatch({ type: "toggle" })}
                  aria-label={`Anciens tableaux (${pastBoards.length}) : dérouler`} aria-expanded={false}>
                  {pastBoards.slice(1, 3).map((b, k) => <span key={b} className="stack-shadow" style={{ transform: `translate(${(k + 1) * 5}px, ${(k + 1) * 5}px)` }} />)}
                  <span className="thumb"><Board prepared={prepared} state={snapshots.get(pastBoards[0])!} theme={boardTheme} font={font}
                    rough={settings.rough} openNotes={new Set()} shifts={p.shifts} /></span>
                  {pastBoards.length > 1 && <span className="stack-count">{pastBoards.length}</span>}
                </button>
              ) : (
                <div className="stack-list" role="list" aria-label="Anciens tableaux">
                  {pastBoards.map((b) => (
                    <button key={b} role="listitem" className="thumb-btn" data-thumb={b} onClick={() => openBoard(b)}
                      aria-label={`Rouvrir le tableau ${b + 1}`}>
                      <span className="thumb"><Board prepared={prepared} state={snapshots.get(b)!} theme={boardTheme} font={font}
                        rough={settings.rough} openNotes={new Set()} shifts={p.shifts} /></span>
                      <span className="thumb-label">Tableau {b + 1}</span>
                    </button>
                  ))}
                  <button className="text-btn small" onClick={() => dispatch({ type: "toggle" })} aria-label="Enrouler la pile">Enrouler</button>
                </div>
              )}
              <button className="stack-hide" onClick={() => set("thumbnails", false)} aria-label="Masquer les miniatures" title="Masquer les miniatures">×</button>
            </div>
          )}
          {pastBoards.length > 0 && !settings.thumbnails && (
            <button className="stack-tab" onClick={() => set("thumbnails", true)} aria-label="Afficher les miniatures">
              ▸ {pastBoards.length} tableau{pastBoards.length > 1 ? "x" : ""}
            </button>
          )}

          {stack.opened !== null && snapshots.has(stack.opened) && (
            <div className="board-opened" role="dialog" aria-label={`Tableau ${stack.opened + 1}`}>
              <Board prepared={prepared} state={snapshots.get(stack.opened)!} theme={boardTheme} font={font} rough={settings.rough}
                openNotes={new Set()} shifts={p.shifts} />
              <button className="close-btn" onClick={closeBoard} aria-label="Rétracter le tableau" title="Rétracter">×</button>
            </div>
          )}

          {gribouLine && (settings.subtitles || gribouLine.read) && (
            <GribouSubtitle line={gribouLine} px={portrait ? PORTRAIT_SUB_PX : compact ? COMPACT_SUB_PX : subtitlePx(subW)} />
          )}
          {tutorLine && !gribouLine && (settings.subtitles || tutorLine.read) && (
            <GribouSubtitle line={tutorLine} px={portrait ? PORTRAIT_SUB_PX : compact ? COMPACT_SUB_PX : subtitlePx(subW)} />
          )}
          {subtitleOn && !gribouLine && !tutorLine && (
            <Subtitle seg={seg} t={pos.t} lines={portrait ? 2 : 1}
              frameWidth={subW} px={portrait ? PORTRAIT_SUB_PX : compact ? COMPACT_SUB_PX : undefined} />
          )}

          {liveStop && (
            <div className="resume-card live-stop" role="dialog" aria-label="Leçon arrêtée" data-testid="live-stop">
              <p className="resume-title">Gribou n&apos;a pas pu finir ce tableau.</p>
              <p>Ce que tu as vu reste là, et rien n&apos;est décompté pour la suite.</p>
              {stopWhy && (
                <p className="live-stop-why" data-testid="live-stop-why" data-stop-kind={stopWhy.kind} style={{ fontSize: 12, opacity: 0.7, wordBreak: "break-word" }}>
                  {stopLine(stopWhy, devMode)}
                </p>
              )}
              <div className="resume-actions">
                <button className="text-btn primary" data-action="retry-live" onClick={retryLive}>Réessayer la suite</button>
                <button className="text-btn" data-action="finish-live" onClick={() => live?.onFinish?.()}>Terminer la leçon</button>
              </div>
            </div>
          )}
          {pauseCard && (
            <div className="resume-card" role="dialog" aria-label="Petite pause" data-testid="pause-card">
              <p className="resume-title">Petite pause</p>
              <p>On s&apos;y remet ?</p>
              <div className="resume-actions">
                <button className="text-btn primary" data-action="resume-pause" onClick={play}>Reprendre</button>
                <button className="text-btn" data-action="finish-pause" onClick={finishLesson}>Terminer la leçon</button>
              </div>
            </div>
          )}
          {!started && resume && (
            <div className="resume-card" role="dialog" aria-label={resume.ended ? "Tableau terminé" : "Petite pause"} data-ended={resume.ended ? "1" : "0"}>
              <p className="resume-title">{resume.ended ? "Tableau terminé" : "Petite pause"}</p>
              {!resume.ended && revisit && <p data-testid="revisit-recall">{revisit.recall}</p>}
              {!resume.ended && revisit?.next && <p data-testid="revisit-next">{revisit.next}</p>}
              <p>{resume.ended ? "Tu le reprends tel quel ou tu le revois depuis le début ?" : "On s'y remet ?"}</p>
              <div className="resume-actions">
                {/* B0g (test of 10/12, point 9): « Reprendre » (the default), or from the start */}
                <button className="text-btn primary" data-action="resume-lesson" autoFocus onClick={() => {
                  unlockSound();
                  setStarted(true);
                  if (resume.ended) p.finish();
                  else p.restore(resume.seg, resume.shown, resume.decided);
                  setResume(null);
                }}>Reprendre</button>
                <button className="text-btn" data-action="restart-lesson" onClick={() => {
                  unlockSound();
                  clearResume(window.localStorage, keptName);
                  setStarted(true);
                  setResume(null);
                  p.restore(0, [], []);
                }}>Revoir depuis le début</button>
                {!resume.ended && (
                  <button className="text-btn" data-action="finish-lesson" onClick={() => {
                    clearResume(window.localStorage, keptName);
                    setStarted(true);
                    p.finish();
                    setResume(null);
                  }}>Terminer la leçon</button>
                )}
              </div>
            </div>
          )}
          {askEnd && !p.ended && (
            <FinishConfirm onYes={() => {
              setAskEnd(false);
              finishLesson();
            }} onNo={() => setAskEnd(false)} />
          )}
          {soundPill && (
            <p className="sound-pill" role="status" data-testid="sound-pill">🔊 Touche l&apos;écran pour le son</p>
          )}
          {started && status === "playing" && !barOpen && (
            <button className="bubble" onClick={() => { p.setPlaying(false); setBarOpen(true); }}
              aria-label="Répondre ou poser une question" title="Répondre ou poser une question">💬</button>
          )}

        </div>
        {barShown && (
          <div ref={setBarEl} className="answer-bar" data-cover="" data-testid="answer-bar" data-visite="question">
            {question && result && (
              // 12/12 (Redouane): the verdict of a clicked choice is said in the tutor's bubble (R31); kept
              // here for screen readers only, never shown twice
              <span className={`${result.correct ? "ok" : "ko"} verdict-said`} role="status">{result.correct ? "Juste !" : "Pas tout à fait."}</span>
            )}
            {question && verdicts[step.id] && (
              <span className={verdicts[step.id].ok === true ? "ok" : verdicts[step.id].ok === false ? "ko" : "note"} role="status"
                data-testid="verdict" data-next={verdicts[step.id].next}>{verdicts[step.id].message}</span>
            )}
            {question && judging && <span className="note" role="status" data-testid="judging">Je regarde ta réponse…</span>}
            {hand === "answering" && (
              <span className="note" role="status" data-testid="hand-reply">{handReply || "Je réfléchis…"}</span>
            )}
            {raisedAsk && hand === "open" && <span className="note" role="status" data-testid="hand-ask">Tu as une question ?</span>}
            {hand === "checking" && <span className="note" role="status" data-testid="hand-check">{handReply || "C'est plus clair ?"}</span>}
            {question && !asking && answered[step.id] !== undefined ? (
              verdicts[step.id]?.ok !== true && (
                <span className="expected" role="status">
                  Réponse attendue : <strong>{expectedAnswer(question)}</strong>
                </span>
              )
            ) : hand === "answering" ? null : (
              <>
                <input value={listening ? "" : draft} data-heard={voiced ? "1" : "0"} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()} autoFocus={!!hand}
                  placeholder={listening ? "Je t'écoute…" : hand ? "Dis ou écris ce que tu veux dire…" : asking ? "Ta question…" : question ? (question.choices ? "Clique un choix au tableau, ou écris ta réponse…" : "Ta réponse…") : "Pose une question…"}
                  aria-label={asking || hand || !question ? "Ta question" : "Ta réponse"} disabled={judging} />
                {/* S13d: one microphone: the same 🎙️ as the pill (barred when off; a click turns it on) */}
                {micOk && (
                  <button className="icon-btn" data-action="mic" data-listening={listening ? "1" : "0"} data-off={listenWanted ? "0" : "1"}
                    {...micHold} onClick={micClick} disabled={judging} aria-pressed={tapTalk ? listening : listenWanted}
                    title={listening ? "Je t'écoute" : tapTalk ? "Parler" : listenWanted ? "Couper le micro" : "Allumer le micro"}
                    aria-label={tapTalk ? (listening ? "Envoyer ce que j'ai dit" : "Parler") : listenWanted ? "Couper le micro" : "Allumer le micro"}>🎙️</button>
                )}
                <button className="text-btn primary" data-action="send" onClick={() => send()} disabled={!draft.trim() || judging}>Envoyer</button>
              </>
            )}
            {micError && <span className="ko" role="alert" data-testid="mic-error">{micError}</span>}
            {/* A1: quick answers: a click is worth a typed answer */}
            {quickRow && (
              <div className="quick-answers" role="group" aria-label="Réponses rapides" data-testid="quick-answers">
                {quickRow.map((b) => (
                  <button key={`${b.kind}${b.index ?? b.text}`} type="button" data-quick={b.kind} data-quick-choice={b.index}
                    data-action={b.kind === "ne-sais-pas" && !quickHandOn ? "dont-know" : undefined} disabled={judging}
                    onClick={() => {
                      if (b.kind === "choix" && b.index !== undefined) p.onChoice(step.id, b.index);
                      else if (b.kind === "ne-sais-pas" && !quickHandOn) dontKnow();
                      else send(b.text);
                    }}>{b.kind === "choix" ? <Notation text={plainNotation(b.text)} /> : b.text}</button>
                ))}
              </div>
            )}
            {question && (
              <>
                <button className="text-btn" onClick={() => hint()} disabled={(hints[step.id] ?? 0) >= question.hints.length}>Indice</button>
                <button className="text-btn" data-action="solution" onClick={() => decide(true)}>Voir la solution</button>
                {/* S11e: after an answer the lesson goes on by itself (step-by-step: a click) */}
                {/* R27 (point 7): never while the answer is judged: its reaction comes first */}
                {!judging && (settings.stepMode || (!result && answered[step.id] === undefined)) && (
                  <button className="text-btn primary" data-action="continue" onClick={() => decide(false)}>Continuer</button>
                )}
              </>
            )}
            {!question && barOpen && hand !== "answering" && (
              <button className="text-btn" data-action="bar-resume" onClick={() => {
                if (hand) return closeHand();
                stopMic(); setBarOpen(false); setAsking(false); void say("reprendre").then(() => p.setPlaying(true));
              }}>Reprendre</button>
            )}
            {!question && !barOpen && (
              <button className="icon-btn" data-action="close-bar" onClick={() => setBarClosed(true)}
                aria-label="Fermer la barre" title="Fermer la barre">×</button>
            )}
            {question && (hints[step.id] ?? 0) > 0 && (
              <span className="hint" role="status" data-testid="hint"><b>Indice :</b>{question.hints[(hints[step.id] ?? 1) - 1]}</span>
            )}
          </div>
        )}
      </main>

      {devDelays && <div className="dev-delays" data-testid="dev-delays" style={{ position: "absolute", top: 4, left: "50%", transform: "translateX(-50%)", font: "12px monospace", background: "#fffc", padding: "2px 6px", zIndex: 50, pointerEvents: "none" }}>{devDelays}</div>}
      {devMode && started && (
        // S13x: the journal of the cuts, readable without the console
        <button type="button" data-testid="dev-copy-barge" style={{ position: "absolute", top: 24, left: "50%", transform: "translateX(-50%)", font: "12px monospace", zIndex: 50 }}
          onClick={(e) => {
            const log = (window as unknown as { __griboardBarge?: { t: number; what: string; detail: string }[] }).__griboardBarge ?? [];
            const text = log.map((l) => `${l.t}\t${l.what}\t${l.detail}`).join("\n") || "(journal vide)";
            const b = e.currentTarget;
            void navigator.clipboard?.writeText(text).then(() => { b.textContent = `Copié (${log.length} lignes)`; }, () => { b.textContent = "Copie refusée"; });
          }}>Copier le journal</button>
      )}
      {devMode && (
        <button type="button" data-testid="dev-record-mic" style={{ position: "absolute", top: 24, left: "calc(50% + 110px)", font: "12px monospace", zIndex: 50 }}
          onClick={recordMic}>{recLeft ? `Enregistrement… ${recLeft} s (arrêter)` : "Enregistrer 60 s"}</button>
      )}
      {cahier && (
        <div ref={gribouRef} className="gribou" aria-hidden="true" data-testid="gribou" data-level={settings.gribouVue} data-mood={mood || undefined}
          data-ecoute={hand === "answering" && handReply === LISTENING ? "1" : undefined}
          data-away={visit ? "1" : undefined} data-big={visit && gribouBig ? "1" : undefined}
          data-out={!visit && !mood && !gribouAct ? "1" : undefined}
          data-act={gribouAct?.act} data-pose={gribouAct?.pose || undefined} data-flip={gribouAct?.flip ? "1" : undefined}
          data-size={gribouSize({ act: gribouAct?.act, away: !!visit })}>
          {mood === "ask" && <span className="gribou-bubble" aria-hidden="true">?</span>}
          <GribouFigure mood={mood} pose={gribouAct?.pose} look={gribouAct?.look} />
        </div>
      )}
      {notice && <div className="setting-notice" role="status" data-testid="setting-notice">{notice}</div>}
      {/* B0g (point 20): step by step, a big arrow « Suivant », always at the same place (bottom
          right of the board, above the controls: never on the text nor the subtitle) */}
      {started && status === "beat-end" && (
        <button type="button" className="step-next" data-action="step-next" onClick={goOn}
          aria-label="Suivant" title="Suivant (espace ou →)">
          <span aria-hidden="true">➜</span><span className="step-next-label">Suivant</span>
        </button>
      )}
      <footer ref={footRef} className="lesson-controls" aria-label="Commandes">
        <div className="chrome-pill bottom-right" data-cover="">
        <button className="icon-btn" onClick={p.prev} aria-label="Temps précédent" title="Temps précédent (←)">⏮</button>
        {status === "beat-end" ? (
          <button className="icon-btn play" data-action="resume" onClick={() => { unlockSound(); p.resume(); }} aria-label="Suivant" title="Suivant (espace)">⏭</button>
        ) : (
          <button className="icon-btn play" data-action="play" onClick={play}
            aria-label={status === "playing" ? "Pause" : status === "ended" ? "Recommencer" : "Lecture"} title="Lecture / pause (espace)">
            {status === "playing" ? "⏸" : status === "ended" ? "↻" : "▶"}
          </button>
        )}
        <button className="icon-btn" onClick={p.next} aria-label="Temps suivant" title="Temps suivant (→)">⏭</button>
        {/* C1: in a notebook « Passer » sits in the menu « ⋯ » (mock-up: ⏮ ⏸ ⏭ only) */}
        {!cahier && (
          <button className="text-btn" data-action="skip" onClick={() => { setStarted(true); p.skip(); }} aria-label="Passer" title="Passer">
            ⤼<span className="label"> Passer</span>
          </button>
        )}
        {/* S13e: no row of dots in the notebook (the steps written ahead do not show): the
            progress is in « Au programme » */}
        {!cahier && jumpBack && (
          <button type="button" className="text-btn jump-back" data-action="jump-back" data-testid="jump-back" onClick={backFromJump}>
            ↩<span className="label"> {JUMP_BACK_LABEL}</span>
          </button>
        )}
        {!cahier && <nav className="progress" aria-label="Étapes">
          {scenario.steps.map((s, i) => OPENING.has(s.id) || isPiece(s.id) ? null : (
            <button key={s.id} className="progress-step" data-state={i < inPlan.owner ? "done" : i === inPlan.owner ? "current" : "todo"}
              style={{ flexGrow: Math.max(1, progress[i]) }} onClick={() => { setStarted(true); jumpTo(i); }}
              aria-label={`Étape ${planPlace(scenario.steps, i, lead).n} : ${planOf(s.id)?.title ?? s.id}`} title={planOf(s.id)?.title ?? s.id}
              aria-current={i === inPlan.owner ? "step" : undefined}>
              <span className="track"><span className="fill" style={{ width: `${i < inPlan.owner ? 100 : i === seg.step ? stepShare * 100 : i === inPlan.owner ? 100 : 0}%` }} /></span>
            </button>
          ))}
        </nav>}
        </div>
        {!cahier && <>{speedSelect}{subtitlesButton}</>}
        <div className={`chrome-pill bottom-center${cahier ? " ask-field" : ""}`} data-cover="" hidden={!!cahier && (barShown || (compact && !canHand))}>
        {cahier ? (
          // C1: one field (mock-up); a click or a typed character opens the bar, as a typed key did
          <button className="ask-input" data-action="ask" data-visite="question" disabled={!started || !!hand || p.waiting}
            onClick={() => { if (canHand) interrupt("typed"); else { p.setPlaying(false); setBarOpen(true); } }}>{cutNote ? cutNote : "Pose une question… ou parle"}</button>
        ) : canOther ? (
          <button className="text-btn" data-action="other" onClick={explainOther} disabled={p.waiting || !started || !!cutNote || !!hand}
            aria-label="Explique-moi autrement" title="Explique-moi autrement">↺<span className="label"> {cutNote ? cutNote : "Explique-moi autrement"}</span></button>
        ) : (
          <span className="soon" title="Bientôt">
            <button className="text-btn" disabled aria-label="Explique-moi autrement (bientôt)">↺<span className="label"> Explique-moi autrement</span></button>
          </span>
        )}
        {cutNote && <span className="note" role="status" data-testid="cut-note">{cutNote}</span>}
        {canHand && micOk && (
          <button className="icon-btn" data-action="listen" data-off={tapTalk || (settings.listen && !listenOff) ? "0" : "1"}
            {...micHold} onClick={micClick} aria-pressed={tapTalk ? listening : settings.listen && !listenOff}
            title={tapTalk ? (listening ? "Je t'écoute : touche pour envoyer" : "Parler (touche, puis parle)") : settings.listen && !listenOff ? "Couper le micro" : listenOff ? "Micro refusé : l'écoute continue est coupée" : "Activer le micro (me couper en parlant)"}
            aria-label={tapTalk ? (listening ? "Envoyer ce que j'ai dit" : "Parler") : settings.listen && !listenOff ? "Couper le micro" : "Activer le micro"}>{cahier ? <MicIcon /> : "🎙️"}</button>
        )}
        {listenNote && <span className="note listen-note" role="status" data-testid="listen-note">{LISTEN_SENTENCE}<MicPrivacy /></span>}
        {/* S13e: one button for the raised hand (« J'ai une question » was a duplicate) */}
        {canHand ? (
          <span className="hand-wrap" ref={handWrap}>
          <button className="text-btn" data-action="hand" data-visite="main" onClick={handClick} aria-pressed={handUp !== null} data-up={handUp !== null ? "1" : "0"}
            disabled={!started || (!!hand && handUp === null)} aria-haspopup={handUp !== null ? "menu" : undefined} aria-expanded={handUp !== null ? handMenu : undefined}
            aria-label={handUp !== null ? "Main levée : que veux-tu ?" : HAND_LABEL} title={handUp !== null ? "Main levée : je te donne la parole à la fin de l'étape (clic : envoyer tout de suite, H pour la baisser)" : `${HAND_LABEL} (H)`}>
            {cahier ? <HandIcon /> : "✋"}<span className="label"> {handUp !== null ? "Main levée" : "J'ai une question"}</span></button>
          {handMenu && handUp !== null && (
            <span className="hand-menu" role="menu" aria-label="Envoyer tout de suite" data-testid="hand-menu">
              {HAND_SENDS.map((text, i) => (
                <button key={text} type="button" role="menuitem" data-hand-send={i} autoFocus={i === 0} onClick={() => handSend(text)}>{text}</button>
              ))}
              <button type="button" role="menuitem" data-hand-send="lever" onClick={() => setHandUp(null)}>Baisser la main</button>
            </span>
          )}
          </span>
        ) : (
          <span className="soon" title="Bientôt">
            <button className="text-btn" disabled aria-label={`${HAND_LABEL} (bientôt)`}>{cahier ? <HandIcon /> : "✋"}<span className="label"> J&apos;ai une question</span></button>
          </span>
        )}
        </div>
        {!cahier && settingsButton}
      </footer>

      {panel === "settings" && <SettingsPanel settings={settings} set={setSetting} onWriting={chooseWriting} speed={p.speed} onSpeed={(v) => { setSpeed(v); setSetting("speed", v); setSetting("speedChosen", true); }} gribouDefault={gribouByLevel(scenario.header.niveau)} onClose={() => setPanel("")} onPreview={() => setPlaying(false)}
        voiceNote={voiceNote} onTutorChange={() => started && live?.onTutor && setVoiceNote(true)}
        onPanel={cahier && compact ? setPanel : undefined} />}
      {/* BETA1: « Remarque »: in the bottom band of the controls, just left of the playback pill
          (the board never draws there, the subtitle sits above it, the answer bar opens in the
          centre); its bubble opens above it, where it covers nothing written nor the subtitle.
          The lesson goes on while the student writes (no pause) */}
      <RemarkButton onOpen={setRemarking} where={() => {
        let moment = 0;
        for (let j = 0; j < pos.seg; j++) moment += lesson[j]?.dur ?? 0;
        moment += Math.min(pos.t, seg?.dur ?? pos.t);
        return {
          lesson: lessonId ?? name, board: scenario.header.title, step: seg?.stepId ?? "", beat: seg ? seg.index : null,
          part: seg?.kind ?? "", moment, tutor: settings.tutor || "défaut",
          mode: [scenario.header.mode, live?.mode].filter(Boolean).join(" · "),
        };
      }} />
      {panel === "report" && <ReportPanel context={{ lesson: lessonId ?? name, board: scenario.header.title, step: step.id }} onClose={() => setPanel("")} />}
      {panel === "history" && (
        <aside className="panel history" aria-label="Historique">
          <div className="panel-head"><h2>Historique</h2><button className="icon-btn" onClick={() => setPanel("")} aria-label="Fermer">×</button></div>
          <ol>
            {history.map((h) => <li key={h.key} className={h.who}>{h.text}</li>)}
          </ol>
        </aside>
      )}

      <ExportSource title={scenario.header.title} cahier={!!cahier} blocks={cahier?.blocks}
        render={() => <Board prepared={prepared} state={shownState} theme="light" font={font} rough={settings.rough} openNotes={NO_NOTES} shifts={p.shifts} inks={inks} hiddenAnnexes={hiddenZones} />} />
      {fullNotebook && cahier && (
        <div className="cahier-full" data-testid="cahier-full">
          <Board prepared={prepared} state={shownState} theme={boardTheme} font={font} rough={settings.rough}
            openNotes={new Set()} shifts={p.shifts} />
        </div>
      )}

      {showFps && <p className="fps" data-fps={perf ? perf.fps.toFixed(0) : ""}>{perf ? `${perf.fps.toFixed(0)} images/s · ${perf.frameMs.toFixed(1)} ms` : "images/s : pendant la lecture"}</p>}

      {/* SG2: the guided tour by Gribou (started by the end card or the menu « ⋯ ») */}
      <Visite page="lecon" ended={started && p.ended} />
      {/* B0a: the account asked past 10 minutes of a live lesson without one */}
      {/* B0b: the minutes of the lesson, counted by the API (active: reading, an answer awaited, an exchange) */}
      {live?.lessonId && (
        // FIA1: stopped by an error of ours (a step, a mini-step, its layout, the delay): no
        // time is counted nor sent from the error until the lesson goes on
        <LessonTimer lessonId={live.lessonId} speed={p.speed} playing={status === "playing" || barOpen || hand !== ""} halted={!!live.stopped || liveStop}
          active={started && status !== "ended" && !pauseCard && !touring && (status === "playing" || p.waiting || barOpen || hand !== "")} />
      )}

    </div>
  );
}

function SettingsPanel({ settings, set, onWriting, onClose, onPreview, onPanel, voiceNote, onTutorChange, gribouDefault = true, speed, onSpeed }: {
  gribouDefault?: boolean; // S13u: who asks by level until the student chooses
  speed?: number; // R6 (point 52): the real speed of the lesson (shown), and the student's choice
  onSpeed?: (v: number) => void;
  voiceNote?: boolean; // S13: « Nouvelle voix à la prochaine étape. »
  onTutorChange?: () => void;
  settings: Settings; set: <K extends keyof Settings>(k: K, v: Settings[K]) => void; onClose: () => void; onPreview?: () => void;
  onPanel?: (panel: "history" | "report") => void; // S11h: the secondary commands, on a phone
  onWriting?: (w: Writing) => void; // B1: « Manuscrite » / « Imprimée » (kept on the account too)
}) {
  const [nameRefused, setNameRefused] = useState(false); // S13i
  return (
    <aside className="panel settings" aria-label="Réglages">
      <div className="panel-head"><h2>Réglages</h2><button className="icon-btn" onClick={onClose} aria-label="Fermer">×</button></div>
      {/* B1: the writing of the board; « Manuscrite » keeps the choice of the handwriting */}
      <fieldset className="writing-choice" data-setting="writing">
        <legend>Écriture du tableau</legend>
        {WRITINGS.map((w) => (
          <label key={w.key} className="check"><input type="radio" name="board-writing" value={w.key} data-writing={w.key}
            checked={writingOf(settings) === w.key} onChange={() => (onWriting ? onWriting(w.key) : undefined)} /> {w.label}</label>
        ))}
      </fieldset>
      {writingOf(settings) === "manuscrite" && (
        <label>Écriture à la main
          <select value={settings.font} onChange={(e) => { set("font", e.target.value); set("handFont", e.target.value); }}>
            {HAND_FONTS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
          </select>
        </label>
      )}
      <label>Vitesse
        <select value={speed ?? settings.speed} onChange={(e) => { const v = Number(e.target.value); if (onSpeed) onSpeed(v); else { set("speed", v); set("speedChosen", true); } }}>
          {SPEEDS.map((s) => <option key={s} value={s}>{speedLabel(s)}</option>)}
        </select>
      </label>
      <label className="check"><input type="checkbox" checked={settings.darkBoard} onChange={(e) => set("darkBoard", e.target.checked)} /> Tableau sombre</label>
      <label className="check"><input type="checkbox" data-setting="voice" checked={settings.voice} onChange={(e) => set("voice", e.target.checked)} /> Voix</label>
      <label>Ton prénom
        <input type="text" data-setting="name" maxLength={NAME_MAX} autoComplete="given-name" placeholder="Facultatif"
          value={settings.name} onChange={(e) => set("name", e.target.value)} onBlur={(e) => {
            // S13i: a forbidden name is never said nor written
            const checked = checkName(e.target.value);
            setNameRefused(checked.refused);
            const name = checked.refused ? "" : cleanName(checked.name);
            set("name", name);
            // B0g: kept on the account too (signed in): « Bonjour … ! » on every device
            if (!checked.refused) void currentMe().then((me) => {
              if (me.connecte && me.eleve?.nom !== (name || null)) void saveFirstName(name);
            });
          }} />
      </label>
      {nameRefused && <p className="note" role="status" data-testid="name-refused">{NAME_REFUSED}</p>}
      <TutorCards compact value={settings.tutor} onChange={(id) => { set("tutor", id); onTutorChange?.(); }} onPreview={onPreview} />
      {voiceNote && <p className="note" role="status" data-testid="voice-note">Nouvelle voix à la prochaine étape.</p>}
      <label className="check"><input type="checkbox" checked={settings.subtitles} onChange={(e) => set("subtitles", e.target.checked)} /> Sous-titres</label>
      <label className="check"><input type="checkbox" checked={settings.stepMode} onChange={(e) => set("stepMode", e.target.checked)} /> Chaque phrase attend « Suivant »</label>
      <label className="check"><input type="checkbox" data-setting="gribou" checked={settings.gribouChoisi ? settings.gribou : gribouDefault} onChange={(e) => set("gribou", e.target.checked)} /> Gribou pose les questions (« Je participe »)</label>
      <label>Gribou
        <select data-setting="gribouVue" value={settings.gribouVue} onChange={(e) => set("gribouVue", e.target.value as GribouLevel)}>
          {GRIBOU_LEVELS.map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
        </select>
      </label>
      <label className="check"><input type="checkbox" data-setting="micAuto" checked={settings.micAuto} onChange={(e) => set("micAuto", e.target.checked)} /> Micro : envoyer après un court silence</label>
      <label>Bruit du feutre : {settings.felt === 0 ? "coupé" : `${Math.round(settings.felt * 100)} %`}
        <input type="range" data-setting="felt" min={0} max={1} step={0.05} value={settings.felt}
          onChange={(e) => set("felt", Number(e.target.value))} />
      </label>
      <label className="check"><input type="checkbox" checked={settings.thumbnails} onChange={(e) => set("thumbnails", e.target.checked)} /> Miniatures des anciens tableaux</label>
      <label>Trait fait main : {settings.rough === 0 ? "désactivé" : settings.rough.toString().replace(".", ",")}
        <input type="range" min={0} max={1.5} step={0.25} value={settings.rough} onChange={(e) => set("rough", Number(e.target.value))} />
      </label>
      {onPanel && (
        <div className="settings-more">
          <button className="text-btn" data-action="open-history" onClick={() => onPanel("history")}>🕘 Historique</button>
          <button className="text-btn" data-action="open-report" onClick={() => onPanel("report")}>⚑ Signaler un problème</button>
        </div>
      )}
      {/* B0g (test of 10/12, point 19): the account (export, sign out, erase) lives on /compte only */}
    </aside>
  );
}


/** B1: tells « Télécharger » how to draw the board whole (light paper, no camera). */
function ExportSource({ title, cahier, blocks, render }: {
  title: string; cahier: boolean; blocks?: { box: readonly number[] }[]; render: () => ReactElement;
}) {
  useEffect(() => {
    setBoardSource({ title, render, paper: BOARD_BG.light, blocks: cahier ? (blocks ?? []).map((b) => [b.box[1], b.box[1] + b.box[3]]) : [] });
  });
  useEffect(() => () => setBoardSource(null), []);
  return null;
}
