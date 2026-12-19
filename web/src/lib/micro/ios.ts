// MIC1: the microphone on iPhone. Every browser of an iPhone or an iPad is WebKit (Safari, and
// Chrome, Firefox, Edge on iOS too). There the browser's own recognition (webkitSpeechRecognition)
// exists but is not reliable: it needs Siri's dictation, and it fights for the microphone with
// our own capture (the voice watch) — trial of 19/12: « J'écoute », then nothing, and not a
// second of audio reached the API. On iOS the microphone records instead (MediaRecorder, AAC in
// MP4) and the recording goes to the API's transcription (Voxtral; DECISIONS 13/12 5 h:
// « Mistral pour Firefox, Brave et Safari »), on the voice watch's own track (one capture).

export interface NavLike {
  userAgent?: string;
  platform?: string;
  maxTouchPoints?: number;
}

const nav = (): NavLike | undefined => (typeof navigator === "undefined" ? undefined : navigator);

/** An iPhone, an iPod or an iPad (iPadOS says « Macintosh », with a touch screen). */
export function isIOS(n: NavLike | undefined = nav()): boolean {
  if (!n) return false;
  const ua = n.userAgent ?? "";
  if (/iPhone|iPad|iPod/.test(ua)) return true;
  return /Macintosh/.test(ua) && (n.maxTouchPoints ?? 0) > 1;
}

/** MIC2: the continuous listening (the microphone open while the tutor speaks, to cut it with the
 * voice) runs everywhere but on iOS: there an open microphone puts the audio session in
 * « play-and-record », which lowered the tutor's voice or sent it to the earpiece (trial of
 * 19/12, 20 h 58). On iOS the tutor is cut with ✋ or 🎙️. */
export function continuousListening(n: NavLike | undefined = nav()): boolean {
  return !isIOS(n);
}

export type BrowserFamily = "ios-safari" | "ios-chrome" | "ios-autre" | "autre";

/** The browser's family, for the traces (never the user agent itself). */
export function browserFamily(n: NavLike | undefined = nav()): BrowserFamily {
  if (!isIOS(n)) return "autre";
  const ua = n?.userAgent ?? "";
  if (/CriOS/.test(ua)) return "ios-chrome";
  if (/FxiOS|EdgiOS|OPiOS|GSA\//.test(ua)) return "ios-autre";
  return "ios-safari";
}
