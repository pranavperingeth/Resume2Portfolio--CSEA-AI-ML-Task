import Home from "./Home";
import { portfolio, previewCSS, exportCSS } from "./artwork";
import { useEffect, useId, useRef, useState } from "react";
import { lazy, Suspense } from "react";
import { uploadResume, chatEdit, downloadZip } from "./api";
import "./App.css";

const Editor = lazy(() => import("@monaco-editor/react"));
const VIEWPORTS = [
  { id: "desktop", label: "Desktop", width: "100%" },
  { id: "tablet", label: "Tablet", width: "768px" },
  { id: "mobile", label: "Mobile", width: "390px" },
];

function buildSrcDoc(html, css) {
  if (!html) return "";
  const styleTag = `<style>\n${css}\n</style>`;
  const linkRegex = /<link[^>]*href=["']style\.css["'][^>]*>/i;
  if (linkRegex.test(html)) {
    return html.replace(linkRegex, () => styleTag);
  }
  if (html.includes("</head>")) {
    return html.replace("</head>", () => `${styleTag}\n</head>`);
  }
  return `${styleTag}\n${html}`;
}

function SparkIcon() {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3Z" />
    </svg>
  );
}

function UploadIcon() {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="17 8 12 3 7 8" />
      <line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <line x1="12" y1="19" x2="12" y2="5" />
      <polyline points="5 12 12 5 19 12" />
    </svg>
  );
}

function DownloadIcon() {
  return (
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="7 10 12 15 17 10" />
      <line x1="12" y1="15" x2="12" y2="3" />
    </svg>
  );
}

function UndoIcon() {
  return (
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M3 7v6h6" />
      <path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13" />
    </svg>
  );
}

function RedoIcon() {
  return (
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M21 7v6h-6" />
      <path d="M3 17a9 9 0 0 1 9-9 9 9 0 0 1 6 2.3L21 13" />
    </svg>
  );
}

export default function App() {
  const [site, setSite] = useState({ html: "", css: "" });
  const [candidateName, setCandidateName] = useState("");
  const [history, setHistory] = useState([]);
  const [redoStack, setRedoStack] = useState([]);
  const [studioView, setStudioView] = useState("preview"); // "preview" | "code" | "split"
  const [viewport, setViewport] = useState("desktop");
  const [activeTab, setActiveTab] = useState("html");
  const [messages, setMessages] = useState([]);
  const [instruction, setInstruction] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingLabel, setLoadingLabel] = useState("");
  const [error, setError] = useState("");
  const [warnings, setWarnings] = useState([]);
  const [showWarnings, setShowWarnings] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [copied, setCopied] = useState(false);

  const fileInputRef = useRef(null);
  const formRef = useRef(null);
  const messagesEndRef = useRef(null);
  const chatInputId = useId();
  const uploadInputId = useId();

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function processPdfFile(file) {
    if (!file) return;
    const isPdf =
      file.type === "application/pdf" ||
      file.name.toLowerCase().endsWith(".pdf");
    if (!isPdf) {
      setError("Please select a valid PDF file.");
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Choose a PDF up to 5 MB.");
      return;
    }
    setLoading(true);
    setLoadingLabel("Extracting resume and building your portfolio...");
    setError("");
    setShowWarnings(false);

    try {
      const data = await uploadResume(file);
      const generated = portfolio(data);
      setSite(generated);
      setStudioView("preview");
      setViewport("desktop");
      setInstruction("");
      setCandidateName(data.resume?.name || "");
      setHistory([]);
      setRedoStack([]);
      setWarnings(generated.warnings);
      setMessages([
        {
          role: "assistant",
          text: `Portfolio ready${data.resume?.name ? ` for ${data.resume.name}` : ""}. Tell me what to tweak — colors, typography, layout, or sections.`,
        },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setLoadingLabel("");
    }
  }

  function handleFileChange(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    processPdfFile(file);
  }

  function handleDrop(e) {
    e.preventDefault();
    setIsDragging(false);
    if (loading) return;
    const file = e.dataTransfer.files?.[0];
    processPdfFile(file);
  }

  async function submitInstruction(rawText) {
    const trimmed = rawText.trim();
    if (!trimmed || !site.html || loading) return;

    setLoading(true);
    setLoadingLabel("Applying your changes...");
    setError("");
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setInstruction("");

    try {
      const data = await chatEdit(site.html, site.css, trimmed);
      setHistory((prev) => [...prev, site]);
      setRedoStack([]);
      setSite({ ...site, html: data.html, css: data.css });
      setWarnings(data.warnings || []);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: "Updated your portfolio." },
      ]);
    } catch (err) {
      setError(err.message);
      setMessages((prev) => [
        ...prev,
        { role: "system", text: `Could not apply edit: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
      setLoadingLabel("");
    }
  }

  function handleFormSubmit(e) {
    e.preventDefault();
    submitInstruction(instruction);
  }

  function handleComposerKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (e.nativeEvent.isComposing || e.keyCode === 229) return;
      formRef.current?.requestSubmit();
    }
  }

  function handleUndo() {
    if (history.length === 0 || loading) return;
    const previous = history[history.length - 1];
    setHistory((prev) => prev.slice(0, -1));
    setRedoStack((prev) => [...prev, site]);
    setSite(previous);
  }

  function handleRedo() {
    if (redoStack.length === 0 || loading) return;
    const next = redoStack[redoStack.length - 1];
    setRedoStack((prev) => prev.slice(0, -1));
    setHistory((prev) => [...prev, site]);
    setSite(next);
  }

  function handleEditorChange(value) {
    setSite((prev) => ({
      ...prev,
      [activeTab]: value ?? "",
    }));
  }

  async function handleCopyCode() {
    try {
      const content = activeTab === "css" ? await exportCSS(site) : site.html;
      if (!content) return;
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("Could not copy to clipboard.");
    }
  }

  const versionNumber = history.length + 1;
  const activeViewport =
    VIEWPORTS.find((v) => v.id === viewport) || VIEWPORTS[0];
  const hasSite = Boolean(site.fallback);

  return (
    <div className="app">
      <input
        id={uploadInputId}
        ref={fileInputRef}
        type="file"
        accept="application/pdf"
        onChange={handleFileChange}
        disabled={loading}
        className="visually-hidden"
      />

      {!hasSite ? (
        <Home
          loading={loading}
          error={error}
          upload={() => fileInputRef.current.click()}
          dragging={isDragging}
          drag={setIsDragging}
          drop={handleDrop}
        />
      ) : (
        <>
          <header className="topbar">
            <div className="brand-group">
              <button
                className="btn ghost"
                disabled={loading}
                onClick={() => {
                  setSite({ html: "", css: "" });
                  setError("");
                  setInstruction("");
                }}
              >
                ← Home
              </button>
              {candidateName && (
                <span className="pill-badge" title={candidateName}>
                  {candidateName}
                </span>
              )}
              {hasSite && (
                <span className="version-badge">v{versionNumber}</span>
              )}
            </div>

            <div className="topbar-actions">
              <button
                type="button"
                className="btn ghost"
                onClick={() => fileInputRef.current?.click()}
                disabled={loading}
              >
                <UploadIcon />
                <span>{hasSite ? "New PDF" : "Upload PDF"}</span>
              </button>

              <div
                className="btn-group"
                role="group"
                aria-label="Version history"
              >
                <button
                  type="button"
                  className="btn icon-btn"
                  onClick={handleUndo}
                  disabled={history.length === 0 || loading}
                  aria-label="Undo last AI edit"
                  title="Undo"
                >
                  <UndoIcon />
                </button>
                <button
                  type="button"
                  className="btn icon-btn"
                  onClick={handleRedo}
                  disabled={redoStack.length === 0 || loading}
                  aria-label="Redo AI edit"
                  title="Redo"
                >
                  <RedoIcon />
                </button>
              </div>

              <button
                type="button"
                className="btn primary"
                onClick={() =>
                  exportCSS(site)
                    .then((css) => downloadZip(site.html, css))
                    .catch((err) => setError(err.message))
                }
                disabled={!hasSite || loading}
              >
                <DownloadIcon />
                <span>Download ZIP</span>
              </button>
            </div>
          </header>

          {error && (
            <div className="error-banner" role="alert">
              <span>{error}</span>
              <button
                type="button"
                className="banner-dismiss"
                onClick={() => setError("")}
                aria-label="Dismiss error"
              >
                ×
              </button>
            </div>
          )}

          <main className="workspace">
            {/* Left: Open WebUI-style Chat Assistant */}
            <section className="chat-pane" aria-label="Assistant chat">
              <div className="chat-scroll">
                <div className="chat-thread">
                  {messages.map((m, i) => (
                    <article key={i} className={`chat-row ${m.role}`}>
                      {m.role !== "system" && (
                        <div className="chat-meta">
                          <span className={`avatar ${m.role}`}>
                            {m.role === "user" ? "Y" : <SparkIcon />}
                          </span>
                          <span className="role-name">
                            {m.role === "user" ? "You" : "Assistant"}
                          </span>
                        </div>
                      )}
                      <div className={`msg-bubble ${m.role}`}>{m.text}</div>
                    </article>
                  ))}

                  {loading && (
                    <article className="chat-row assistant" aria-live="polite">
                      <div className="chat-meta">
                        <span className="avatar assistant">
                          <SparkIcon />
                        </span>
                        <span className="role-name">Assistant</span>
                      </div>
                      <div className="msg-bubble assistant thinking">
                        <span className="dots" aria-hidden="true">
                          <span />
                          <span />
                          <span />
                        </span>
                        <span>{loadingLabel || "Working..."}</span>
                      </div>
                    </article>
                  )}
                  <div ref={messagesEndRef} />
                </div>
              </div>

              <div className="composer-dock">
                <form
                  ref={formRef}
                  className="composer-pill"
                  onSubmit={handleFormSubmit}
                >
                  <button
                    type="button"
                    className="composer-attach"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={loading}
                    aria-label="Upload a different PDF resume"
                    title="Upload PDF"
                  >
                    <UploadIcon />
                  </button>

                  <label htmlFor={chatInputId} className="visually-hidden">
                    Describe a portfolio change
                  </label>
                  <textarea
                    id={chatInputId}
                    rows={1}
                    placeholder={
                      hasSite
                        ? "Ask to change layout, colors, fonts, or sections..."
                        : "Upload a PDF resume first..."
                    }
                    value={instruction}
                    onChange={(e) => setInstruction(e.target.value)}
                    onKeyDown={handleComposerKeyDown}
                    disabled={!hasSite || loading}
                  />

                  <button
                    type="submit"
                    className="composer-send"
                    disabled={!hasSite || loading || !instruction.trim()}
                    aria-label="Send instruction"
                    title="Send (Enter)"
                  >
                    <SendIcon />
                  </button>
                </form>
                <p className="composer-hint">
                  Press <kbd>Enter</kbd> to send · <kbd>Shift</kbd>+
                  <kbd>Enter</kbd> for new line
                </p>
              </div>
            </section>

            {/* Right: Artifact Studio (Preview / Code / Split) */}
            <section className="studio-pane" aria-label="Portfolio studio">
              <div className="studio-toolbar">
                <div
                  className="segmented"
                  role="group"
                  aria-label="Studio view mode"
                >
                  {["preview", "code", "split"].map((mode) => (
                    <button
                      key={mode}
                      type="button"
                      className={
                        studioView === mode ? "seg-btn active" : "seg-btn"
                      }
                      aria-pressed={studioView === mode}
                      onClick={() => setStudioView(mode)}
                    >
                      {mode[0].toUpperCase() + mode.slice(1)}
                    </button>
                  ))}
                </div>

                <div className="studio-controls">
                  {warnings.length > 0 && (
                    <button
                      type="button"
                      className={`warning-pill ${showWarnings ? "open" : ""}`}
                      aria-expanded={showWarnings}
                      onClick={() => setShowWarnings((v) => !v)}
                    >
                      {warnings.length}{" "}
                      {warnings.length === 1 ? "warning" : "warnings"}
                    </button>
                  )}

                  {(studioView === "preview" || studioView === "split") && (
                    <div
                      className="segmented compact"
                      role="group"
                      aria-label="Preview viewport size"
                    >
                      {VIEWPORTS.map((vp) => (
                        <button
                          key={vp.id}
                          type="button"
                          className={
                            viewport === vp.id ? "seg-btn active" : "seg-btn"
                          }
                          aria-pressed={viewport === vp.id}
                          onClick={() => setViewport(vp.id)}
                        >
                          {vp.label}
                        </button>
                      ))}
                    </div>
                  )}

                  {(studioView === "code" || studioView === "split") && (
                    <div className="code-toolbar-group">
                      <div
                        className="segmented compact"
                        role="group"
                        aria-label="Code file"
                      >
                        <button
                          type="button"
                          className={
                            activeTab === "html" ? "seg-btn active" : "seg-btn"
                          }
                          aria-pressed={activeTab === "html"}
                          onClick={() => setActiveTab("html")}
                        >
                          index.html
                        </button>
                        <button
                          type="button"
                          className={
                            activeTab === "css" ? "seg-btn active" : "seg-btn"
                          }
                          aria-pressed={activeTab === "css"}
                          onClick={() => setActiveTab("css")}
                        >
                          style.css
                        </button>
                      </div>
                      <button
                        type="button"
                        className="btn ghost small"
                        onClick={handleCopyCode}
                        disabled={!hasSite}
                      >
                        {copied ? "Copied" : "Copy"}
                      </button>
                    </div>
                  )}
                </div>
              </div>

              {showWarnings && warnings.length > 0 && (
                <div className="warnings-drawer">
                  <ul>
                    {warnings.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className={`studio-body view-${studioView}`}>
                {(studioView === "code" || studioView === "split") && (
                  <div className="editor-surface">
                    <Suspense fallback="Loading editor…">
                      <Editor
                        height="100%"
                        language={activeTab}
                        theme="vs-dark"
                        value={site[activeTab]}
                        onChange={handleEditorChange}
                        options={{
                          minimap: { enabled: false },
                          fontSize: 13,
                          wordWrap: "on",
                          padding: { top: 12 },
                          scrollBeyondLastLine: false,
                        }}
                      />
                    </Suspense>
                  </div>
                )}

                {(studioView === "preview" || studioView === "split") && (
                  <div className="preview-stage">
                    <iframe
                      title="Portfolio Preview"
                      sandbox=""
                      srcDoc={buildSrcDoc(site.html, previewCSS(site))}
                      className="preview-frame"
                      style={{ maxInlineSize: activeViewport.width }}
                    />
                  </div>
                )}
              </div>
            </section>
          </main>
        </>
      )}
    </div>
  );
}
