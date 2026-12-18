import motionCSS from "./portfolioMotion.css?raw";
// Vite resolves file names at build time. Only images in the current design
// are requested by the preview or embedded in the standalone stylesheet.
const files = import.meta.glob("./assets/art/*.webp", {
  query: "?url",
  import: "default",
  eager: true,
});
const motion = import.meta.glob("./assets/motion/*.webp", {
  query: "?url",
  import: "default",
  eager: true,
});
const art = new Map(
  Object.entries({ ...files, ...motion }).map(([path, url]) => [
    path.replace("./assets/", "").replace(".webp", ""),
    url,
  ]),
);
const reference =
  /url\(\s*["']?(?:\.\/)?((?:art|motion)\/[a-z0-9_-]+)\.webp["']?\s*\)/gi;
const palette = {
  cube: "#22dca5",
  chip: "#ac77ff",
  layers: "#679fff",
  signal: "#51dca1",
  coil: "#ff983d",
  gear: "#679cf6",
  bearing: "#ecac45",
  turbine: "#68bded",
  satellite: "#5792f5",
  molecule: "#00cadf",
  flask: "#39d978",
  helix: "#f36ba4",
  crystal: "#97a1ff",
  towers: "#c6ac83",
  bridge: "#f07c3a",
  wave: "#25aef2",
  orbit: "#ac89ff",
  knot: "#f07646",
  gem: "#32d7b6",
  bloom: "#fc649a",
};
const related = {
  cube: ["layers", "signal", "wave", "chip"],
  chip: ["signal", "satellite", "coil", "layers"],
  coil: ["signal", "turbine", "chip", "bearing"],
  gear: ["turbine", "bearing", "layers", "wave"],
  molecule: ["flask", "crystal", "helix", "gem"],
  helix: ["molecule", "bloom", "crystal", "wave"],
  bridge: ["towers", "layers", "crystal", "wave"],
  turbine: ["satellite", "gear", "bearing", "wave"],
  wave: ["layers", "signal", "cube", "knot"],
};
function assetKey(path, fallback) {
  return art.has(path) ? path : path.split("/")[0] + "/" + fallback;
}

function fallbackArt(resume) {
  const fields = [
    resume?.headline,
    ...(resume?.education ?? []).map(({ degree, field }) =>
      [degree, field].join(" "),
    ),
    (resume?.projects ?? []).map((p) => p.title).join(" "),
    resume?.skills?.join(" "),
  ];
  for (const text of fields) {
    if (!text) continue;
    if (/chemical|chemistry|petrochem|catalys|polymer/i.test(text))
      return "molecule";
    if (/biotech|biology|biomed|genomics/i.test(text)) return "helix";
    if (/civil|structural|construction/i.test(text)) return "bridge";
    if (/architecture|urban design/i.test(text)) return "towers";
    if (/electrical|\beee\b|power systems/i.test(text)) return "coil";
    if (/electronics|embedded|\bece\b|vlsi/i.test(text)) return "chip";
    if (/mechanical|\bmech\b|solidworks/i.test(text)) return "gear";
    if (/aerospace|aeronautic/i.test(text)) return "turbine";
    if (/computer science|software|\bcse\b/i.test(text)) return "cube";
    if (/data science|machine learning|analytics/i.test(text)) return "wave";
  }
  return "orbit";
}

function insertArt(parent, attr, key) {
  const item = parent.ownerDocument.createElement("div");
  item.setAttribute(attr, key);
  item.setAttribute("aria-hidden", "true");
  parent.prepend(item);
  return item;
}

export function portfolio({ html, css, resume, warnings = [] }) {
  const fallback = fallbackArt(resume);
  const doc = new DOMParser().parseFromString(html, "text/html");
  const heading = doc.querySelector("h1");
  let centerpiece = doc.querySelector("[data-scene]");
  if (!centerpiece && heading) {
    const hero =
      heading.closest(".hero, section, header") || heading.parentElement;
    const previous = hero.querySelector(
      ".sculpture:empty,.hero-art:empty,.hero-visual:empty",
    );
    if (previous) {
      previous.setAttribute("data-scene", fallback);
      previous.setAttribute("aria-hidden", "true");
    } else {
      const item = insertArt(heading.parentElement, "data-scene", fallback);
      item.classList.add("inset-art");
      heading.before(item);
    }
    centerpiece = doc.querySelector("[data-scene]");
  }
  // Fill gaps only on initial generation. Subsequent edits may remove any scene.
  const used = new Set(
    [...doc.querySelectorAll("[data-scene],[data-study]")].map(
      (el) => el.dataset.scene || el.dataset.study,
    ),
  );
  const choices = related[centerpiece?.dataset.scene] ||
    related[fallback] || ["orbit", "knot", "bloom", "layers", "wave"];
  const work = doc.querySelector(
    '[id*="project" i],.projects,#work,[data-work]',
  );
  const cards = work?.querySelectorAll("article,.project-card,.project") || [];
  const targets = cards.length
    ? cards
    : doc.querySelectorAll("main section article");
  const limit = cards.length ? 5 : 3;
  for (const target of targets) {
    if (used.size >= limit) break;
    if (
      target.closest("article article") ||
      target.querySelector("[data-study],[data-scene],img,h1")
    )
      continue;
    const subject = fallbackArt({ headline: target.textContent });
    const next =
      subject !== "orbit" && !used.has(subject)
        ? subject
        : choices.find((k) => !used.has(k));
    if (!next) break;
    insertArt(target, "data-study", next);
    used.add(next);
  }
  if (used.size === 1) {
    const section =
      work || doc.querySelector("main section:not(:has(h1)):has(h2)");
    const title = section?.querySelector("h2");
    const key = choices.find((k) => !used.has(k));
    if (key && title && !section.querySelector("[data-study]")) {
      const illustration = insertArt(section, "data-study", key);
      title.after(illustration);
    }
  }
  return {
    html: "<!doctype html>\n" + doc.documentElement.outerHTML,
    css,
    fallback,
    warnings: warnings.map((w) =>
      w.includes("using default template")
        ? "AI design was unavailable. Your resume is ready to review and edit."
        : w,
    ),
  };
}

// Keep generated effects out of chat requests. Rebuild from the current HTML
// so undo, manual edits, preview and download always use the same art.
function stylesheet(site) {
  const rules = new Set();
  for (const [, role, name] of site.html.matchAll(
    /\bdata-(scene|study)=["']([a-z0-9_-]+)["']/gi,
  )) {
    const key = art.has("art/" + name) ? name : site.fallback;
    if (role === "scene") rules.add(`:root{--cover-tint:${palette[key]}}`);
    const moving =
      role === "scene" ? '--turntable:url("motion/' + key + '.webp");' : "";
    rules.add(
      `[data-${role}="${name}"]{--tint:${palette[key]};--still:url("art/${key}.webp");${moving}}`,
    );
  }
  return rules.size ? [motionCSS, ...rules, site.css].join("\n") : site.css;
}

function resolve(css, fallback, sources) {
  return css.replace(
    reference,
    (_, path) => `url("${sources.get(assetKey(path, fallback))}")`,
  );
}

export function previewCSS(site) {
  return resolve(stylesheet(site), site.fallback, art);
}

async function inlineImage(url) {
  if (url.startsWith("data:")) return url;
  const response = await fetch(url);
  if (!response.ok)
    throw new Error("Could not load portfolio artwork. Please retry.");
  const blob = await response.blob();
  return new Promise((ok, fail) => {
    const reader = new FileReader();
    reader.onload = () => ok(reader.result);
    reader.onerror = () => fail(reader.error);
    reader.readAsDataURL(blob);
  });
}

export async function exportCSS(site) {
  const css = stylesheet(site);
  const keys = new Set(
    Array.from(css.matchAll(reference), ([, path]) =>
      assetKey(path, site.fallback),
    ),
  );
  const sources = new Map(
    await Promise.all(
      Array.from(keys, async (key) => [key, await inlineImage(art.get(key))]),
    ),
  );
  return resolve(css, site.fallback, sources);
}
