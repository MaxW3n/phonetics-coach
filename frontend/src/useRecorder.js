import { useRef, useState } from "react";

export function useRecorder(onDone) {
  const [recording, setRecording] = useState(false);
  const [level, setLevel] = useState(0);
  const recorder = useRef(null);

  async function start() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = [];

    const context = new AudioContext();
    const analyser = context.createAnalyser();
    context.createMediaStreamSource(stream).connect(analyser);
    const samples = new Float32Array(analyser.fftSize);

    const timer = setInterval(() => {
      analyser.getFloatTimeDomainData(samples);
      const sumOfSquares = samples.reduce((sum, sample) => sum + sample * sample, 0);
      const loudness = Math.sqrt(sumOfSquares / samples.length);
      // Loudness is heard on a log scale: -60 dB (silence) becomes 0, 0 dB becomes 100.
      const decibels = 20 * Math.log10(loudness || 0.001);
      const current = Math.min(100, Math.max(0, ((decibels + 60) / 60) * 100));
      // Falls slowly so the meter doesn't say "Louder" in the gaps between words.
      setLevel((previous) => Math.max(current, previous - 1.5));
    }, 50);

    const mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (event) => chunks.push(event.data);
    mediaRecorder.onstop = () => {
      clearInterval(timer);
      stream.getTracks().forEach((track) => track.stop());
      context.close();
      setLevel(0);
      setRecording(false);
      onDone(new Blob(chunks, { type: mediaRecorder.mimeType }));
    };
    mediaRecorder.start();
    recorder.current = mediaRecorder;
    setRecording(true);
  }

  function stop() {
    recorder.current.stop();
  }

  return { recording, level, start, stop };
}
