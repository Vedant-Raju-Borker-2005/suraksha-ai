import type { RiskLevel } from "../types";

let audioCtx: AudioContext | null = null;
let lastBeepAt = 0;

export function playRiskAlertSound(level: RiskLevel, enabled = true): void {
  if (!enabled || level === "LOW") return;
  const nowMs = Date.now();
  const minInterval = level === "CRITICAL" ? 700 : level === "HIGH" ? 1300 : 2500;
  if (nowMs - lastBeepAt < minInterval) return;
  lastBeepAt = nowMs;

  try {
    const AudioContextClass = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioContextClass) return;
    if (!audioCtx) audioCtx = new AudioContextClass();
    if (audioCtx.state === "suspended") {
      void audioCtx.resume();
    }

    const playTone = (freq: number, delay: number, duration: number, gainVal: number) => {
      if (!audioCtx) return;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = level === "CRITICAL" ? "sawtooth" : "sine";
      osc.frequency.setValueAtTime(freq, audioCtx.currentTime + delay);
      gain.gain.setValueAtTime(gainVal, audioCtx.currentTime + delay);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + delay + duration);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(audioCtx.currentTime + delay);
      osc.stop(audioCtx.currentTime + delay + duration);
    };

    if (level === "MEDIUM") {
      playTone(540, 0, 0.14, 0.08);
    } else if (level === "HIGH") {
      playTone(760, 0, 0.12, 0.12);
      playTone(920, 0.15, 0.16, 0.12);
    } else if (level === "CRITICAL") {
      playTone(980, 0, 0.11, 0.16);
      playTone(1240, 0.13, 0.11, 0.16);
      playTone(980, 0.26, 0.14, 0.16);
    }
  } catch {
    // Ignore autoplay blocks gracefully
  }
}

