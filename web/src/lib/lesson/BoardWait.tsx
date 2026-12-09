// C2: the start of a lesson. No waiting screen any more: the student lands on the paper of the
// board at once, and the waiting phrase is written on it with the felt pen (an empty text: the
// bare paper, behind the card of the tutors). The real board (LessonScreen) takes over as soon
// as the session is there.
export const WAIT_TEXT = "Le tuteur prépare ta leçon…";

export function BoardWait({ text }: { text: string }) {
  return (
    <div className="board-wait" data-testid="board-wait">
      {text && (
        <p className="board-wait-text" role="status" data-testid="live-waiting">
          <span>{text}</span>
        </p>
      )}
    </div>
  );
}
