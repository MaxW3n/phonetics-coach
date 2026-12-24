import { useEffect, useRef, useState } from "react";

// Records the mic and samples its loudness 20 times a second, from 0 (silent) to 100.
export function useRecorder(onDone) {
  const [recording, setRecording] = useState(false);
  const [levels, setLevels] = useState([]);
  const stopMic = useRef(null);
  const recorder = useRef(null);

  // Leaving the screen mid-recording must turn the mic off and drop the recording.
  useEffect(() => () => stopMic.current?.(), []);

  async function start() {
    // Browsers boost quiet mics by default, which would make the volume drawing wrong.
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { autoGainControl: false } });
    const chunks = [];
    const recorded = [];

    const context = new AudioContext();
    const analyser = context.createAnalyser();
    context.createMediaStreamSource(stream).connect(analyser);
    const samples = new Float32Array(analyser.fftSize);

    const timer = setInterval(() => {
      analyser.getFloatTimeDomainData(samples);
      const sumOfSquares = samples.reduce((sum, sample) => sum + sample * sample, 0);
      const loudness = Math.sqrt(sumOfSquares / samples.length);
      // Loudness is heard on a log scale: -60 dB (silence) becomes 0, -10 dB (shouting) becomes 100.
      const decibels = 20 * Math.log10(loudness || 0.001);
      const level = Math.min(100, Math.max(0, ((decibels + 60) / 50) * 100));
      const previous = recorded.at(-1) ?? 0;
      recorded.push((level + previous) / 2);
      setLevels([...recorded]);
    }, 50);

    stopMic.current = () => {
      clearInterval(timer);
      stream.getTracks().forEach((track) => track.stop());
      context.close();
      stopMic.current = null;
    };

    const mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (event) => chunks.push(event.data);
    mediaRecorder.onstop = () => {
      // Already null when the screen was closed, which also ends the recording.
      if (!stopMic.current) return;
      stopMic.current();
      setRecording(false);
      onDone(new Blob(chunks, { type: mediaRecorder.mimeType }), recorded);
    };
    mediaRecorder.start();
    recorder.current = mediaRecorder;
    setLevels([]);
    setRecording(true);
  }

  function stop() {
    recorder.current.stop();
  }

  return { recording, levels, start, stop };
}
