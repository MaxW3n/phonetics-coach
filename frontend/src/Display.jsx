import { useEffect, useState } from "react";
import { load, save } from "./storage.js";

const LOOKS = [
  { id: "light", name: "Light" },
  { id: "dark", name: "Dark" },
  { id: "contrast", name: "High contrast" },
];
const TEXT_SIZES = [100, 125, 150, 200];

function defaults() {
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  return { look: prefersDark ? "dark" : "light", hue: 205, tone: 55, brightness: 50, textSize: 100 };
}

export function useDisplay() {
  const [display, setDisplay] = useState(() => ({ ...defaults(), ...load("display", {}) }));

  // style.css builds every color from these, so the page updates as a slider moves.
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.look = display.look;
    root.style.setProperty("--hue", display.hue);
    root.style.setProperty("--tone", display.tone / 100);
    root.style.setProperty("--brightness", display.brightness / 100);
    root.style.fontSize = `${display.textSize}%`;
  }, [display]);

  function change(changes) {
    const next = { ...display, ...changes };
    setDisplay(next);
    save("display", next);
  }

  return [display, change];
}

export function DisplayPanel({ display, change }) {
  const colorsLocked = display.look === "contrast";
  return (
    <section id="display-panel" className="display-panel" aria-label="Display settings">
      <Choice title="Look" name="look" options={LOOKS} value={display.look} onChange={(look) => change({ look })} />
      <Slider title="Color" className="rainbow" max={360} value={display.hue} disabled={colorsLocked} onChange={(hue) => change({ hue })} />
      <Slider title="Tone" low="Calm" high="Vivid" max={100} value={display.tone} disabled={colorsLocked} onChange={(tone) => change({ tone })} />
      <Slider title="Brightness" low="Darker" high="Brighter" max={100} value={display.brightness} disabled={colorsLocked} onChange={(brightness) => change({ brightness })} />
      <Choice
        title="Text size"
        name="text-size"
        options={TEXT_SIZES.map((size) => ({ id: size, name: `${size}%` }))}
        value={display.textSize}
        onChange={(textSize) => change({ textSize })}
      />
      <button className="quiet" onClick={() => change(defaults())}>Reset display</button>
    </section>
  );
}

function Choice({ title, name, options, value, onChange }) {
  return (
    <fieldset className="choice">
      <legend>{title}</legend>
      <div>
        {options.map((option) => (
          <label key={option.id}>
            <input type="radio" name={name} checked={value === option.id} onChange={() => onChange(option.id)} />
            <span>{option.name}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function Slider({ title, low, high, max, value, disabled, className, onChange }) {
  return (
    <label className="slider">
      <span>{title}</span>
      <input type="range" className={className} min="0" max={max} value={value} disabled={disabled} onChange={(event) => onChange(Number(event.target.value))} />
      <small><span>{low}</span><span>{high}</span></small>
    </label>
  );
}
