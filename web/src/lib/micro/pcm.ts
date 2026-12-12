// STT1: the microphone's samples turned into what the stream providers take: PCM 16 bits,
// mono, 16 kHz (the audio context runs at the device's rate, 44.1 or 48 kHz).
export const RATE = 16_000;

/** Level of a chunk (root mean square, 0 to 1): the voice detection of the stream. */
export function rms(f: Float32Array): number {
  let sum = 0;
  for (let i = 0; i < f.length; i++) sum += f[i] * f[i];
  return f.length ? Math.sqrt(sum / f.length) : 0;
}

/** Float samples (-1 to 1) to 16-bit integers. */
export function toPcm16(f: Float32Array): Int16Array {
  const out = new Int16Array(f.length);
  for (let i = 0; i < f.length; i++) {
    const v = Math.max(-1, Math.min(1, f[i]));
    out[i] = v < 0 ? Math.round(v * 0x8000) : Math.round(v * 0x7fff);
  }
  return out;
}

/** Down to 16 kHz, chunk after chunk (the fractional position is kept between chunks): each
 * output sample is the mean of the input samples it covers (a simple low-pass). */
export class Resampler {
  private pos = 0; // position of the next output sample in the input, from the chunk start
  constructor(private readonly from: number, private readonly to = RATE) {}

  push(input: Float32Array): Float32Array {
    if (this.from === this.to) return input;
    const step = this.from / this.to;
    const out: number[] = [];
    while (this.pos + step <= input.length) {
      const a = Math.max(0, Math.floor(this.pos));
      const b = Math.max(a + 1, Math.floor(this.pos + step));
      let sum = 0;
      for (let i = a; i < b; i++) sum += input[i];
      out.push(sum / (b - a));
      this.pos += step;
    }
    this.pos -= input.length;
    return Float32Array.from(out);
  }
}

/** Seconds of 16 kHz samples. */
export const secondsOf = (samples: number) => samples / RATE;
