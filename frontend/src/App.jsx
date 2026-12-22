import { useEffect, useState } from "react";
import { GOALS } from "./sentences.js";
import { DisplayPanel, useDisplay } from "./Display.jsx";
import Practice from "./Practice.jsx";
import Start from "./Start.jsx";

// The address holds the current screen (#food/2), so the browser's back button works.
function useAddress() {
  const [address, setAddress] = useState(window.location.hash);
  useEffect(() => {
    function update() {
      setAddress(window.location.hash);
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return address;
}

export default function App() {
  const address = useAddress();
  const [display, changeDisplay] = useDisplay();
  const [showDisplay, setShowDisplay] = useState(false);

  const [goalId, sentenceNumber] = address.slice(1).split("/");
  const goal = GOALS.find(({ id }) => id === goalId);
  const number = Number(sentenceNumber);
  const practicing = Boolean(goal?.sentences[number - 1]);

  return (
    <>
      <header>
        {practicing ? <a href="#">Back to start</a> : <strong>Phonetics Coach</strong>}
        {practicing && <span>{goal.name}, {number} of {goal.sentences.length}</span>}
        <button className="quiet" aria-expanded={showDisplay} aria-controls="display-panel" onClick={() => setShowDisplay(!showDisplay)}>
          {showDisplay ? "Close display" : "Display"}
        </button>
      </header>
      {showDisplay && <DisplayPanel display={display} change={changeDisplay} />}
      {practicing ? <Practice key={address} goal={goal} number={number} /> : <Start />}
    </>
  );
}
