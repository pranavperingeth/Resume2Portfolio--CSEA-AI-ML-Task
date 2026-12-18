import { useRef } from "react";

import "./home.css";

export default function Home({ upload, loading, dragging, drag, drop, error }) {
  const help = useRef();
  return (
    <div className="home">
      <svg
        className="contours"
        viewBox="0 0 1600 900"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        {Array.from({ length: 60 }, (_, i) => (
          <path
            key={i}
            d={`M -100 ${180 + 8 * i} C 305 ${60 + 14 * i}, 202 ${1040 - 6 * i}, 840 ${825 + i * 3} S 1330 ${-120 + 16 * i}, 1720 ${240 + i * 7}`}
          />
        ))}
      </svg>
      <header>
        <div className="wrap">
          <strong>
            <svg width="32" height="32" viewBox="0 0 32 32" fill="currentColor">
              <path d="M1 9 16 1 31 9 16 17ZM1 16l5-2.7 10 5.4 10-5.4 5 2.7-15 8ZM1 23l5-2.7 10 5.4 10-5.4 5 2.7-15 8Z" />
            </svg>
            Resume2Portfolio
          </strong>
          <nav>
            <button onClick={() => help.current.showModal()}>
              How it works
            </button>
          </nav>
        </div>
      </header>
      <main className="wrap">
        <div className="intro">
          <div>
            <h1>
              Turn your resume
              <br />
              into a portfolio.
            </h1>
            <p>
              Upload a PDF and get a website built around your work. Refine it
              with AI, then download it.
            </p>
            <button
              className={"uploadBox " + (dragging ? "over" : "")}
              disabled={loading}
              onClick={upload}
              onDragOver={(e) => {
                e.preventDefault();
                drag(true);
              }}
              onDragLeave={() => drag(false)}
              onDrop={drop}
            >
              <b>
                <svg
                  width="19"
                  height="19"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                >
                  <path d="M12 15V3m-5 5 5-5 5 5M3 15v5h18v-5" />
                </svg>
                {loading ? "Building portfolio…" : "Upload resume"}
              </b>
              <span aria-live="polite">
                {loading
                  ? "Reading your PDF and designing your site…"
                  : "or drop your PDF here · Up to 5 MB"}
              </span>
            </button>
            {error && <p role="alert">{error}</p>}
          </div>
        </div>
      </main>
      <dialog ref={help}>
        <button className="outline" onClick={() => help.current.close()}>
          Close ×
        </button>
        <h2>How it works</h2>
        <ol>
          <li>Upload a PDF to generate your portfolio.</li>
          <li>
            Check the details, ask AI for edits or change the code directly.
          </li>
          <li>
            Download the ZIP and publish the files together on a static host.
          </li>
        </ol>
      </dialog>
    </div>
  );
}
