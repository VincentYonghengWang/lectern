import { useEffect, useMemo, useRef, useState } from "react";
import { createJob, fetchHealth, fetchPersonas, getJob } from "./api";

const DEMO_SCRIPT =
  "Welcome to today's lecture on single-cell genomics. We'll explore how individual cells reveal tissue heterogeneity. First, the core technology. Then key findings. Finally, clinical applications.";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function App() {
  const [healthOk, setHealthOk] = useState(false);
  const [personas, setPersonas] = useState([]);
  const [slides, setSlides] = useState([]);
  const [scriptText, setScriptText] = useState("");
  const [personaId, setPersonaId] = useState("p1");
  const [jobId, setJobId] = useState(null);
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const timerRef = useRef(null);

  useEffect(() => {
    fetchHealth().then(() => setHealthOk(true)).catch(() => setHealthOk(false));
    fetchPersonas()
      .then((data) => {
        setPersonas(data);
        if (data[0]) setPersonaId(data[0].id);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!jobId) return undefined;
    const startedAt = Date.now();
    timerRef.current = window.setInterval(async () => {
      try {
        setElapsed(Math.floor((Date.now() - startedAt) / 1000));
        const next = await getJob(jobId);
        setJob(next);
        if (next.status === "done" || next.status === "failed") {
          window.clearInterval(timerRef.current);
        }
      } catch (err) {
        setError(err.message);
        window.clearInterval(timerRef.current);
      }
    }, 2000);
    return () => window.clearInterval(timerRef.current);
  }, [jobId]);

  const thumbnails = useMemo(
    () =>
      slides.map((file) => ({
        name: file.name,
        url: URL.createObjectURL(file),
        file,
      })),
    [slides],
  );

  useEffect(
    () => () => {
      thumbnails.forEach((thumb) => URL.revokeObjectURL(thumb.url));
    },
    [thumbnails],
  );

  const canSubmit = slides.length > 0 && scriptText.trim().length > 0 && scriptText.length <= 4500;

  function onFilesSelected(fileList) {
    const incoming = Array.from(fileList);
    const pptxFiles = incoming.filter((file) => file.name.toLowerCase().endsWith(".pptx"));
    const next = pptxFiles.length > 0 ? pptxFiles.slice(0, 1) : incoming.slice(0, 10);
    setSlides(next);
  }

  async function onTryDemo() {
    const demoFiles = await Promise.all(
      [1, 2, 3].map(async (id) => {
        const response = await fetch(`/demo_slides/${id}.png`);
        const blob = await response.blob();
        return new File([blob], `demo-slide-${id}.png`, { type: blob.type });
      }),
    );
    setSlides(demoFiles);
    setScriptText(DEMO_SCRIPT);
    setPersonaId("p1");
    setJob(null);
    setJobId(null);
    setError("");
  }

  async function onGenerate() {
    setError("");
    setJob({ status: "queued", stage: "queued", progress_pct: 0 });
    setElapsed(0);
    try {
      const data = await createJob({ slides, scriptText, personaId });
      setJobId(data.job_id);
    } catch (err) {
      setError(err.message);
      setJob(null);
    }
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(251,191,36,0.18),_transparent_30%),radial-gradient(circle_at_bottom_right,_rgba(14,165,233,0.15),_transparent_28%),linear-gradient(180deg,_#0c0a09,_#1c1917)]">
      <div className="mx-auto flex min-h-screen max-w-7xl flex-col gap-8 px-6 py-8 lg:flex-row">
        <section className="w-full rounded-3xl border border-stone-800 bg-stone-900/70 p-6 shadow-2xl backdrop-blur lg:w-3/5">
          <div className="mb-6 flex items-start justify-between gap-4">
            <div>
              <p className="text-sm uppercase tracking-[0.3em] text-amber-300">LectureForge</p>
              <h1 className="mt-2 text-4xl font-semibold text-stone-50">Slides + script to lecture video</h1>
              <p className="mt-3 max-w-2xl text-stone-300">
                Slide-first lecture generation with a compact presenter PiP designed for fast demos.
              </p>
            </div>
            <div className={`rounded-full px-3 py-1 text-sm ${healthOk ? "bg-emerald-500/20 text-emerald-300" : "bg-rose-500/20 text-rose-300"}`}>
              {healthOk ? "Backend Ready" : "Backend Offline"}
            </div>
          </div>

          <div
            className="rounded-3xl border border-dashed border-stone-700 bg-stone-950/60 p-6"
            onDragOver={(event) => event.preventDefault()}
            onDrop={(event) => {
              event.preventDefault();
              onFilesSelected(event.dataTransfer.files);
            }}
          >
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-xl font-medium text-stone-100">Slides</h2>
                <p className="text-sm text-stone-400">PNG/JPG slides or one PPTX deck.</p>
              </div>
              <label className="inline-flex cursor-pointer items-center rounded-full bg-amber-300 px-4 py-2 text-sm font-medium text-stone-950">
                Choose Files
                <input
                  className="hidden"
                  type="file"
                  multiple
                  accept="image/png,image/jpeg,.pptx,application/vnd.openxmlformats-officedocument.presentationml.presentation"
                  onChange={(event) => onFilesSelected(event.target.files)}
                />
              </label>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-4 md:grid-cols-3">
              {thumbnails.length === 0 ? (
                <div className="col-span-full rounded-2xl border border-stone-800 bg-stone-900/50 p-6 text-sm text-stone-400">
                  Drop slides here or use the demo bundle.
                </div>
              ) : (
                thumbnails.map((thumb, index) => (
                  <div key={`${thumb.name}-${index}`} className="overflow-hidden rounded-2xl border border-stone-800 bg-stone-900">
                    {thumb.file.type.includes("presentation") || thumb.name.toLowerCase().endsWith(".pptx") ? (
                      <div className="flex h-32 items-center justify-center bg-stone-950 text-center text-sm font-medium text-stone-200">
                        PPTX Deck
                      </div>
                    ) : (
                      <img alt={thumb.name} className="h-32 w-full object-cover" src={thumb.url} />
                    )}
                    <div className="flex items-center justify-between gap-2 p-3 text-xs text-stone-300">
                      <span className="truncate">{thumb.name}</span>
                      <button
                        className="rounded-full border border-stone-700 px-2 py-1 text-stone-300 hover:border-rose-400 hover:text-rose-300"
                        onClick={() => setSlides((current) => current.filter((_, idx) => idx !== index))}
                        type="button"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="mt-6">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-xl font-medium text-stone-100">Script</h2>
              <span className={`text-sm ${scriptText.length > 4500 ? "text-rose-300" : "text-stone-400"}`}>{scriptText.length}/4500</span>
            </div>
            <textarea
              className="min-h-52 w-full rounded-3xl border border-stone-800 bg-stone-950/70 p-4 text-stone-100 outline-none transition focus:border-amber-300"
              placeholder="Paste the lecture narration here."
              value={scriptText}
              onChange={(event) => setScriptText(event.target.value)}
            />
          </div>

          <div className="mt-6">
            <h2 className="text-xl font-medium text-stone-100">Presenter</h2>
            <div className="mt-4 grid gap-4 md:grid-cols-3">
              {personas.map((persona) => (
                <button
                  key={persona.id}
                  type="button"
                  onClick={() => setPersonaId(persona.id)}
                  className={`overflow-hidden rounded-3xl border text-left transition ${
                    personaId === persona.id
                      ? "border-amber-300 bg-amber-300/10"
                      : "border-stone-800 bg-stone-950/60 hover:border-stone-600"
                  }`}
                >
                  <img alt={persona.name} className="h-44 w-full object-cover" src={persona.face_url} />
                  <div className="p-4">
                    <p className="text-lg font-medium text-stone-100">{persona.name}</p>
                    <p className="text-sm text-stone-400">Lecture-ready preset voice and avatar</p>
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="mt-8 flex flex-wrap gap-3">
            <button
              className="rounded-full border border-stone-700 px-5 py-3 text-sm font-medium text-stone-200 hover:border-stone-500"
              onClick={onTryDemo}
              type="button"
            >
              Try Demo
            </button>
            <button
              className="rounded-full bg-amber-300 px-5 py-3 text-sm font-semibold text-stone-950 disabled:cursor-not-allowed disabled:bg-stone-700 disabled:text-stone-400"
              disabled={!canSubmit}
              onClick={onGenerate}
              type="button"
            >
              Generate Video
            </button>
          </div>
        </section>

        <aside className="w-full rounded-3xl border border-stone-800 bg-stone-900/70 p-6 shadow-2xl backdrop-blur lg:w-2/5">
          {!job && !error && (
            <div className="rounded-3xl border border-stone-800 bg-stone-950/60 p-6">
              <h2 className="text-2xl font-medium text-stone-100">Build Tips</h2>
              <p className="mt-3 text-stone-300">3-5 slides and 60-180 seconds of narration work best for a clean lecture demo.</p>
              <a className="mt-4 inline-block text-amber-300 underline" href={`${API_BASE}/public/uploads/example.mp4`} target="_blank" rel="noreferrer">
                View Example
              </a>
            </div>
          )}

          {job && job.status !== "done" && job.status !== "failed" && (
            <div className="rounded-3xl border border-amber-300/30 bg-amber-300/10 p-6">
              <p className="text-sm uppercase tracking-[0.2em] text-amber-200">In Progress</p>
              <h2 className="mt-2 text-3xl font-medium text-stone-50">{job.stage}</h2>
              <p className="mt-4 text-stone-300">Elapsed {elapsed}s</p>
              <div className="mt-4 h-3 overflow-hidden rounded-full bg-stone-800">
                <div className="h-full bg-amber-300 transition-all" style={{ width: `${job.progress_pct || 0}%` }} />
              </div>
            </div>
          )}

          {job?.status === "done" && (
            <div className="space-y-4 rounded-3xl border border-emerald-300/30 bg-emerald-300/10 p-6">
              <h2 className="text-2xl font-medium text-stone-50">Lecture Ready</h2>
              <video className="w-full rounded-2xl bg-black" controls src={job.video_url} />
              <div className="flex gap-3">
                <a className="rounded-full bg-emerald-300 px-4 py-2 text-sm font-semibold text-stone-950" href={job.video_url}>
                  Download
                </a>
                <button
                  className="rounded-full border border-stone-700 px-4 py-2 text-sm text-stone-100"
                  onClick={() => {
                    setJob(null);
                    setJobId(null);
                    setError("");
                  }}
                  type="button"
                >
                  Generate Another
                </button>
              </div>
            </div>
          )}

          {(error || job?.status === "failed") && (
            <div className="rounded-3xl border border-rose-300/30 bg-rose-300/10 p-6">
              <h2 className="text-2xl font-medium text-stone-50">Something went wrong</h2>
              <p className="mt-3 text-stone-300">{job?.error || error}</p>
              <button
                className="mt-5 rounded-full bg-rose-300 px-4 py-2 text-sm font-semibold text-stone-950"
                onClick={onGenerate}
                type="button"
              >
                Retry
              </button>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}

export default App;
