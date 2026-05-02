import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Brush,
  Download,
  History,
  ImageUp,
  Loader2,
  Menu,
  MessageSquare,
  MoreVertical,
  Palette,
  Plus,
  Repeat,
  RotateCcw,
  SendHorizontal,
  Share2,
  Settings,
  ThumbsDown,
  ThumbsUp,
  Upload,
  X,
} from "lucide-react";
import "./styles.css";

const API_BASE = "http://127.0.0.1:8000";
const COLOR_WORDS: Record<string, string> = {
  red: "#FF0000",
  maroon: "#8B1E3F",
  yellow: "#F3C623",
  gold: "#D8A31A",
  blue: "#1F4F99",
  indigo: "#243B73",
  green: "#1F7A5C",
  black: "#111111",
  white: "#FFFFFF",
  orange: "#D96B2B",
  pink: "#D85B8C",
  purple: "#6F3FA0",
};

type UploadedDesign = {
  design_id: string;
  filename: string;
  image_url: string;
};

type UploadedImageState = {
  file: File;
  previewUrl: string;
  design: UploadedDesign | null;
};

type GenerationResult = {
  job_id: string;
  status: string;
  image_url: string | null;
  message: string;
};

type Mode = "text-to-image" | "image-to-image" | "upscale";
type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  imageUrl?: string;
  text?: string;
  statusText?: string;
};

function App() {
  const [uploadedImage, setUploadedImage] = useState<UploadedImageState | null>(null);
  const [composerImage, setComposerImage] = useState<UploadedImageState | null>(null);
  const [editedImage, setEditedImage] = useState<string | null>(null);
  const [promptText, setPromptText] = useState("");
  const [targetColor, setTargetColor] = useState("#FF0000");
  const [selectedMode, setSelectedMode] = useState<Mode>("image-to-image");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [result, setResult] = useState<GenerationResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const outputUrl = useMemo(() => {
    if (editedImage) return editedImage;
    if (!result?.image_url) return null;
    return `${API_BASE}${result.image_url}`;
  }, [editedImage, result]);

  async function handleUpload(file: File) {
    if (!["image/jpeg", "image/jpg", "image/png", "image/webp"].includes(file.type)) {
      setError("Please upload a JPG, JPEG, PNG, or WEBP image.");
      return;
    }

    const previewUrl = URL.createObjectURL(file);
    setUploadedImage((current) => {
      if (current?.previewUrl) URL.revokeObjectURL(current.previewUrl);
      return { file, previewUrl, design: null };
    });
    setBusy(true);
    setError(null);
    const body = new FormData();
    body.append("file", file);

    try {
      const response = await fetch(`${API_BASE}/api/designs/upload`, { method: "POST", body });
      if (!response.ok) throw new Error(await response.text());
      const design = await response.json();
      const uploaded = { file, previewUrl, design };
      setUploadedImage(uploaded);
      setComposerImage(uploaded);
      setResult(null);
      setEditedImage(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  function removeUploadedImage() {
    setUploadedImage((current) => {
      if (current?.previewUrl) URL.revokeObjectURL(current.previewUrl);
      return null;
    });
    setComposerImage(null);
  }

  async function runGeneration(nextMode = selectedMode) {
    setBusy(true);
    setError(null);

    const userPrompt = promptText.trim();
    const requestedColor = extractColorFromPrompt(userPrompt) || targetColor;
    const imageForRequest = composerImage || uploadedImage;

    if (nextMode === "image-to-image") {
      try {
        const response = await fetch(`${API_BASE}/api/edit-color`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            mode: "edit",
            design_id: imageForRequest?.design?.design_id,
            image: imageForRequest?.design?.design_id,
            prompt: userPrompt,
            targetColor: requestedColor,
            preserveBackground: true,
          }),
        });
        if (!response.ok) throw new Error(await response.text());
        const nextResult = await response.json();
        const generatedUrl = nextResult.image_url ? `${API_BASE}${nextResult.image_url}` : undefined;
        setResult(nextResult);
        setEditedImage(generatedUrl || null);
        appendConversationTurn({
          userImageUrl: imageForRequest?.previewUrl,
          userText: userPrompt || "Edit this image",
          assistantImageUrl: generatedUrl,
          assistantText: nextResult.message,
        });
        setComposerImage(null);
        setPromptText("");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Color edit failed.");
      } finally {
        setBusy(false);
      }
      return;
    }

    const endpoint = `/api/generate/${nextMode}`;
    const finalPrompt = nextMode === "text-to-image" ? buildCreatePrompt(promptText) : promptText;
    const body = {
      mode: nextMode === "text-to-image" ? "create" : "upscale",
      prompt: nextMode === "upscale" ? "" : finalPrompt,
      negative_prompt:
        nextMode === "text-to-image"
          ? "blurry, distorted, broken repeat, watermark, text, logo, uneven layout, low quality, artifacts, messy background"
          : "background color change, layout change, new pattern, distorted motifs, blur, artifacts, extra panels, text, watermark, before-after comparison",
      design_id: nextMode === "text-to-image" ? undefined : imageForRequest?.design?.design_id,
      strength: 0.65,
      guidance_scale: 8,
      image_guidance_scale: 2,
    };

    try {
      const response = await fetch(`${API_BASE}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok) throw new Error(await response.text());
      const nextResult = await response.json();
      const generatedUrl = nextResult.image_url ? `${API_BASE}${nextResult.image_url}` : undefined;
      setResult(nextResult);
      setEditedImage(generatedUrl || null);
      appendConversationTurn({
        userImageUrl: nextMode === "text-to-image" ? undefined : imageForRequest?.previewUrl,
        userText: userPrompt || (nextMode === "upscale" ? "Upscale this image" : "Create a textile pattern"),
        assistantImageUrl: generatedUrl,
        assistantText: nextResult.message,
      });
      setComposerImage(null);
      setPromptText("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed.");
    } finally {
      setBusy(false);
    }
  }

  function appendConversationTurn({
    userImageUrl,
    userText,
    assistantImageUrl,
    assistantText,
  }: {
    userImageUrl?: string;
    userText: string;
    assistantImageUrl?: string;
    assistantText?: string;
  }) {
    setMessages((current) => [
      ...current,
      {
        id: crypto.randomUUID(),
        role: "user",
        imageUrl: userImageUrl,
        text: userText,
      },
      {
        id: crypto.randomUUID(),
        role: "assistant",
        imageUrl: assistantImageUrl,
        statusText: assistantText,
      },
    ]);
  }

  return (
    <main
      className="relative min-h-screen overflow-hidden bg-cover bg-center bg-fixed"
      style={{ backgroundImage: "url('/assets/background4.jpg')" }}
    >
      <div className="absolute inset-0 bg-[#3f463b]/50" />
      <div className="absolute inset-0 bg-gradient-to-b from-black/10 via-transparent to-black/18" />

      <div className="relative z-10 flex min-h-screen">
        <aside className="hidden w-72 shrink-0 border-r border-white/10 bg-[#241f1a]/82 p-4 text-[#f5ede2] backdrop-blur md:flex md:flex-col">
          <div className="mb-8 flex items-center justify-between">
            <button className="grid h-10 w-10 place-items-center rounded-full text-[#f5ede2] hover:bg-white/10" title="Menu">
              <Menu size={20} />
            </button>
            <button className="grid h-10 w-10 place-items-center rounded-full text-[#f5ede2] hover:bg-white/10" title="Settings">
              <Settings size={20} />
            </button>
          </div>

          <button className="mb-6 inline-flex min-h-11 items-center gap-3 rounded-full bg-white/12 px-4 text-sm font-semibold text-[#fff7ed] hover:bg-white/18">
            <Plus size={18} />
            New design chat
          </button>

          <nav className="space-y-2 text-sm text-[#f5ede2]">
            <button className="flex w-full items-center gap-3 rounded-full px-3 py-2 text-left hover:bg-white/10">
              <MessageSquare size={17} />
              Textile editor
            </button>
            <button className="flex w-full items-center gap-3 rounded-full px-3 py-2 text-left hover:bg-white/10">
              <History size={17} />
              Recent generations
            </button>
            <button className="flex w-full items-center gap-3 rounded-full px-3 py-2 text-left hover:bg-white/10">
              <Repeat size={17} />
              Tile previews
            </button>
          </nav>

          <div className="mt-auto rounded-lg border border-white/10 bg-white/10 p-3 text-xs leading-5 text-[#efe4d4]">
            Build Indian textile prompts, preserve motifs, recolor patterns, and upscale final designs.
          </div>
        </aside>

        <section className="flex min-w-0 flex-1 flex-col">
          <header className="flex h-16 items-center justify-between px-4 md:px-8">
            <div>
              <p className="text-sm font-bold uppercase text-[#ffd7a1]">Indian Textile AI Studio</p>
              <p className="hidden text-sm text-[#f3e8d8] sm:block">Gemini-inspired creative workspace for pattern generation</p>
            </div>
            <button className="rounded-full border border-white/15 bg-black/25 px-4 py-2 text-sm font-semibold text-[#fff7ed] shadow-sm backdrop-blur">
              Portfolio MVP
            </button>
          </header>

          <div className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 pb-6 md:px-8">
            {messages.length === 0 && (
              <section className="grid flex-1 place-items-center py-16">
                <div className="w-full max-w-3xl text-center">
                  <p className="mb-3 text-lg font-semibold text-[#ffd7a1]">Hello, designer.</p>
                  <h1 className="mb-5 text-4xl font-semibold leading-tight tracking-normal text-[#fff7ed] drop-shadow md:text-6xl">
                    What textile pattern should we create today?
                  </h1>
                  <p className="mx-auto max-w-2xl text-base leading-7 text-[#f3e8d8]">
                    Upload a reference pattern or describe a new Indian textile design to generate, edit, recolor, or upscale.
                  </p>
                </div>
              </section>
            )}

            {(messages.length > 0 || error || result) && (
              <section className="flex-1 space-y-16 py-6">
                {messages.map((message) =>
                  message.role === "user" ? (
                    <article key={message.id} className="ml-auto flex w-full max-w-2xl flex-col items-end gap-3">
                      {message.imageUrl && (
                        <img
                          className="max-h-[260px] max-w-[520px] rounded-2xl border border-white/12 object-contain shadow-sm"
                          src={message.imageUrl}
                          alt="Uploaded textile pattern"
                        />
                      )}
                      {message.text && (
                        <div className="flex items-center gap-3">
                          <button className="grid h-9 w-9 place-items-center rounded-full text-[#f3e8d8] hover:bg-white/10" title="Copy">
                            <Repeat size={18} />
                          </button>
                          <button className="grid h-9 w-9 place-items-center rounded-full text-[#f3e8d8] hover:bg-white/10" title="Edit prompt">
                            <Palette size={18} />
                          </button>
                          <p className="max-w-xl rounded-full bg-black/35 px-5 py-3 text-base font-semibold text-[#fff7ed] shadow-sm backdrop-blur">
                            {message.text}
                          </p>
                        </div>
                      )}
                    </article>
                  ) : (
                    <article key={message.id} className="mr-auto flex w-full max-w-3xl gap-4">
                      <div className="mt-10 grid h-10 w-10 shrink-0 place-items-center rounded-full text-[#ffd7a1]">
                      <Brush size={30} />
                      </div>
                      <div className="min-w-0">
                        {message.imageUrl && (
                          <div className="rounded-3xl bg-[#fffaf2]/96 p-4 shadow-sm">
                            <img
                              className="mx-auto max-h-[450px] max-w-[450px] rounded-2xl bg-white object-contain"
                              src={message.imageUrl}
                              alt="Generated textile pattern"
                            />
                          </div>
                        )}
                        <div className="mt-4 flex flex-wrap items-center gap-2 text-[#d7cfbf]">
                          <button className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10" title="Like">
                            <ThumbsUp size={18} />
                          </button>
                          <button className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10" title="Dislike">
                            <ThumbsDown size={18} />
                          </button>
                          <button className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10" title="Regenerate" onClick={() => void runGeneration()}>
                            <RotateCcw size={18} />
                          </button>
                          <button className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10" title="Share">
                            <Share2 size={18} />
                          </button>
                          {message.imageUrl && (
                            <a className="grid h-9 w-9 place-items-center rounded-full text-[#d7cfbf] hover:bg-white/10" href={message.imageUrl} download title="Download">
                              <Download size={18} />
                            </a>
                          )}
                          <button
                            className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
                            disabled={busy}
                            onClick={() => void runGeneration("upscale")}
                            title="Upscale"
                          >
                            <ImageUp size={18} />
                          </button>
                          <button className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10" title="More">
                            <MoreVertical size={18} />
                          </button>
                        </div>
                        {message.statusText && (
                          <p className="mt-2 text-sm text-[#c7f4d5]">{message.statusText}</p>
                        )}
                      </div>
                    </article>
                  ),
                )}

                {error && <p className="rounded-xl bg-black/35 p-3 text-[#ffb4a6] shadow-sm backdrop-blur">{error}</p>}
              </section>
            )}

            <section className="sticky bottom-0 pb-4">
              <div className="rounded-[28px] border border-white/12 bg-[#171a16]/82 p-3 shadow-2xl backdrop-blur">
                {composerImage && (
                  <div className="mb-3 flex items-center gap-3 rounded-2xl border border-white/10 bg-white/10 p-2">
                    <div className="relative h-16 w-16 shrink-0 overflow-hidden rounded-xl border border-white/15 bg-black/20">
                      <img className="h-full w-full object-cover" src={composerImage.previewUrl} alt="Uploaded textile preview" />
                      <button
                        className="absolute right-1 top-1 grid h-5 w-5 place-items-center rounded-full bg-black/70 text-white hover:bg-black"
                        onClick={() => setComposerImage(null)}
                        title="Remove image from this prompt"
                        type="button"
                      >
                        <X size={12} />
                      </button>
                    </div>
                    <div className="min-w-0 text-sm text-[#fff7ed]">
                      <p className="truncate font-semibold">{composerImage.file.name}</p>
                      <p className="text-xs text-[#c8bcaa]">Image will be submitted with your prompt</p>
                    </div>
                  </div>
                )}

                <textarea
                  className="min-h-[92px] w-full resize-none border-0 bg-transparent px-2 py-2 text-base leading-6 text-[#fff7ed] outline-none placeholder:text-[#c8bcaa]"
                  value={promptText}
                  onChange={(event) => setPromptText(event.target.value)}
                  placeholder="Ask the studio to recolor, generate, edit, or upscale a textile pattern..."
                />

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <label className="inline-flex min-h-10 cursor-pointer items-center justify-center gap-2 rounded-full bg-white/12 px-4 text-sm font-semibold text-[#fff7ed] hover:bg-white/18">
                      <Upload size={16} />
                      Upload
                      <input
                        className="hidden"
                        type="file"
                        accept="image/png,image/jpeg,image/jpg,image/webp"
                        onChange={(event) => {
                          const file = event.target.files?.[0];
                          if (file) void handleUpload(file);
                        }}
                      />
                    </label>
                    <button
                      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-full px-4 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-45 ${selectedMode === "image-to-image" ? "bg-textile-teal text-white" : "bg-white/12 text-[#fff7ed]"}`}
                      onClick={() => setSelectedMode("image-to-image")}
                    >
                      <Palette size={16} />
                      Edit
                    </button>
                    <button className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-full px-4 text-sm font-semibold ${selectedMode === "text-to-image" ? "bg-textile-teal text-white" : "bg-white/12 text-[#fff7ed]"}`} onClick={() => setSelectedMode("text-to-image")}>
                      <Brush size={16} />
                      Create
                    </button>
                    <button
                      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-full px-4 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-45 ${selectedMode === "upscale" ? "bg-textile-teal text-white" : "bg-white/12 text-[#fff7ed]"}`}
                      onClick={() => setSelectedMode("upscale")}
                    >
                      <ImageUp size={16} />
                      Upscale
                    </button>
                    <label className="inline-flex min-h-10 items-center gap-2 rounded-full bg-white/12 px-4 text-sm font-semibold text-[#fff7ed]">
                      Color
                      <input
                        className="h-6 w-8 cursor-pointer rounded border-0 bg-transparent p-0"
                        type="color"
                        value={targetColor}
                        onChange={(event) => setTargetColor(event.target.value)}
                        title="Target motif color"
                      />
                    </label>
                  </div>

                  <button
                    className="grid h-11 w-11 place-items-center rounded-full bg-textile-leaf text-white shadow-sm disabled:cursor-not-allowed disabled:opacity-50"
                    disabled={busy}
                    onClick={() => void runGeneration()}
                    title={`Run ${selectedMode.replaceAll("-", " ")}`}
                  >
                    {busy ? <Loader2 className="animate-spin" size={20} /> : <SendHorizontal size={20} />}
                  </button>
                </div>
              </div>
            </section>
          </div>
        </section>
      </div>
    </main>
  );
}

function extractColorFromPrompt(prompt: string) {
  const normalized = prompt.toLowerCase();
  const hexMatch = normalized.match(/#[0-9a-f]{6}\b/i);
  if (hexMatch) return hexMatch[0].toUpperCase();

  for (const [name, hex] of Object.entries(COLOR_WORDS)) {
    if (new RegExp(`\\b${name}\\b`, "i").test(normalized)) {
      return hex;
    }
  }
  return null;
}

function buildCreatePrompt(userPrompt: string) {
  const trimmedPrompt = userPrompt.trim();
  return trimmedPrompt || "make it elegant and suitable for saree border design";
}

createRoot(document.getElementById("root")!).render(<App />);
