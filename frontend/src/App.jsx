import { useRef, useState } from "react";

const LEVELS = ["High", "Medium", "Low"];

// Each severity has its own pitch and number of beeps
const SOUNDS = {
  High: { frequency: 1000, beeps: 3, message: "High severity" },
  Medium: { frequency: 700, beeps: 2, message: "Medium severity" },
  Low: { frequency: 400, beeps: 1, message: "Low severity" },
  None: { frequency: 600, beeps: 0, message: "No potholes detected" },
};

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const speak = (text) =>
  new Promise((resolve) => {
    const speech = new SpeechSynthesisUtterance(text);
    speech.onend = resolve;
    speech.onerror = resolve;
    window.speechSynthesis.speak(speech);
  });

function App() {
  const audioRef = useRef(null);
  const turnRef = useRef(0);
  const [preview, setPreview] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [soundOn, setSoundOn] = useState(true);

  const getAudio = () => {
    if (!audioRef.current) audioRef.current = new AudioContext();
    audioRef.current.resume();
    return audioRef.current;
  };

  const stopSound = () => {
    turnRef.current += 1;
    window.speechSynthesis.cancel();
  };

  const beep = (frequency, count) => {
    const ctx = getAudio();
    for (let i = 0; i < count; i++) {
      const oscillator = ctx.createOscillator();
      const gain = ctx.createGain();
      const start = ctx.currentTime + i * 0.4;

      oscillator.frequency.value = frequency;
      gain.gain.value = 0.2;
      oscillator.connect(gain).connect(ctx.destination);
      oscillator.start(start);
      oscillator.stop(start + 0.2);
    }
  };

  // Plays the given levels one after another
    // Announces each level in order, including the missing ones
  const playSounds = async (levels, potholes = data.potholes) => {
    if (!soundOn) return;
    stopSound();
    const turn = turnRef.current;

    for (const level of levels) {
      if (turn !== turnRef.current) return;
      const { frequency, beeps, message } = SOUNDS[level];
      const found = potholes.some((p) => p.severity === level);

      if (found) {
        beep(frequency, beeps);
        await wait(beeps * 400);
      }
      if (turn !== turnRef.current) return;
      await speak(found ? message : `No ${level} severity`);
      await wait(300);
    }
  };

  const toggleSound = () => {
    stopSound();
    setSoundOn(!soundOn);
  };

  const detect = async (file) => {
    if (loading || !file || !file.type.startsWith("image/")) return;

    stopSound();
    if (soundOn) getAudio(); // unlock audio during the user's click
    setPreview(URL.createObjectURL(file));
    setData(null);
    setError("");
    setLoading(true);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
      const response = await fetch(`${API_URL}/detect`, {
        method: "POST",
        body: formData,
      });
      if (!response.ok) throw new Error("Request failed");
      const result = await response.json();
      setData(result);

      // Announce all levels in High, Medium, Low order
      playSounds(LEVELS, result.potholes);
    } catch {
      setError("Detection failed. Please check that the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    detect(e.dataTransfer.files[0]);
  };

  const handleChange = (e) => {
    detect(e.target.files[0]);
    e.target.value = ""; // allows selecting the same photo again
  };

  const countOf = (level) =>
    data.potholes.filter((p) => p.severity === level).length;

  return (
    <div className="page">
      <button className="sound" onClick={toggleSound}>
        {soundOn ? "Sound: On" : "Sound: Off"}
      </button>

      <header>
        <h1>Road Damage Detection</h1>
        <p>Upload a road image to detect potholes and estimate severity.</p>
      </header>

      <label
        className="dropzone"
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
      >
        <input type="file" accept="image/*" hidden onChange={handleChange} />
        {preview ? (
          <div className="frame">
            <img src={data ? data.image : preview} alt="Road" />
            {loading && <div className="scan" />}
          </div>
        ) : (
          <div>
            <h2>Click or drop a photo here</h2>
            <p>Detection starts automatically</p>
          </div>
        )}
      </label>

      {loading && <p className="status">Scanning the road...</p>}
      {error && <p className="status error">{error}</p>}

      {data && (
        <section>
          <div className="banner">
            {data.count === 0
              ? "No potholes detected"
              : `Potholes detected: ${data.count}`}
          </div>

          <div className="stats">
            {LEVELS.map((level) => (
              <div
                key={level}
                className={`stat ${level.toLowerCase()}`}
                onClick={() => playSounds([level])}
              >
                <strong>{countOf(level)}</strong>
                <span>{level}</span>
              </div>
            ))}
          </div>

          {data.potholes.map((p) => (
            <div key={p.id} className={`row ${p.severity.toLowerCase()}`}>
              <b>Pothole {p.id}</b>
              <span>{p.severity} severity</span>
              <span>Confidence: {Math.round(p.confidence * 100)}%</span>
              <span>Area: {p.area_percent}%</span>
              <div className="bar">
                <div style={{ width: `${p.confidence * 100}%` }} />
              </div>
            </div>
          ))}

          <p className="note">
            Click a colored box to hear its sound. Severity is estimated from box size.
          </p>
        </section>
      )}
    </div>
  );
}

export default App;