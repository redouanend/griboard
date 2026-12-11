// P1 (DECISIONS 11/12 02 h 10, privacy of the microphone): said once, next to the microphone,
// with the first sentence on listening (`listen-note`): where the voice goes, and a link to the
// paragraph of the privacy policy (opened in another tab: the lesson stays).
import { MIC_PRIVACY_HREF } from "@/lib/legal/texts";

export const MIC_PRIVACY_SENTENCE = "Ta voix est transcrite par ton navigateur (ou par Mistral s'il ne sait pas le faire).";
export const MIC_PRIVACY_LINK = "Ce que ça veut dire";

export function MicPrivacy() {
  return (
    <span className="mic-privacy" data-testid="mic-privacy">
      {" "}
      {MIC_PRIVACY_SENTENCE}{" "}
      <a href={MIC_PRIVACY_HREF} target="_blank" rel="noopener noreferrer" data-legal="micro">
        {MIC_PRIVACY_LINK}
      </a>
    </span>
  );
}
