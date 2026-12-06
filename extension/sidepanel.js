// Shows whatever background.js stored. textContent only: captions are untrusted.
function fill(dl, rows) {
  dl.replaceChildren();
  for (const [label, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value ?? "not found";
    dl.append(dt, dd);
  }
}

function render({ capture, result, status, error }) {
  const statusEl = document.getElementById("status");
  if (status === "captured") statusEl.textContent = "Captured.";
  else if (status === "loading") statusEl.textContent = "Checking…";
  else if (status === "error") {
    statusEl.textContent = "Verification service not reachable. The post details below were captured; try again in a moment.";
    console.warn("[SMCRD]", error); // technical detail for us, not for the user
  }
  else if (status === "done") {
    const v = verdict(result);
    statusEl.textContent =
      v === "could_not_look"
        ? "Could not check this media: none of the checks could run (e.g. the file could not be downloaded). This says nothing about the post."
        : v === "nothing_found"
          ? "No earlier appearance found — this is not a clearance. The checks ran; they found no older copy."
          : "Earlier appearance found.";
    // A thumbnail is one frame of the video, so a match (or no match) on it is a weaker claim.
    if (capture?.checked_thumbnail) {
      statusEl.textContent += " Note: only the video's thumbnail was checked, not the video itself.";
    }
  }

  if (capture) {
    fill(document.getElementById("capture"), [
      ["Media URL", capture.media_url],
      ["Checked by the service", capture.checked_thumbnail
        ? "Video thumbnail only (weaker than checking the video)"
        : capture.checked_url ? "The media itself" : null],
      ["Media URL expires", capture.media_url_expires],
      ["Text on media (alt)", capture.media_alt],
      ["Video poster", capture.video_poster],
      ["Caption", capture.post_caption],
      ["Author", capture.post_author],
      ["Timestamp", capture.post_date
        ? `${capture.post_date}${capture.post_date_source === "video_id" ? " (from video ID)" : ""}${capture.post_date_source === "shortcode" ? " (from post ID, ±1 min)" : ""}`
        : null],
      ["Permalink", capture.post_url],
      ["Platform", capture.platform],
      ["Media type", capture.media_type],
      ["Capture problem", capture.capture_error],
    ]);
  }

  const resultDl = document.getElementById("result");
  const raw = document.getElementById("raw");
  // Only shows the result block when there is a result. Captured data always stays visible.
  document.getElementById("service").hidden = !result;
  if (!result) { resultDl.replaceChildren(); raw.textContent = ""; return; }

  const e = result.earliest_known_appearance;
  const a = result.attested_context;
  const v = verdict(result);
  const failed = result.probes_failed || [];
  const looked = (result.probes_run || []).filter((p) => !failed.includes(p));
  fill(resultDl, [
    ["Confidence tier", result.confidence_tier],
    ["Earliest known appearance", e
      ? `${e.date} · ${e.source} (${e.evidence_type})`
      : v === "could_not_look"
        ? "Not checked — the checks could not run."
        : "No earlier appearance found — this is not a clearance."],
    // A distance only means something next to the measure that produced it:
    // crop_segments 6 and pdq 6 are not the same claim, and the same match can
    // read 6 on one scale and 118 on the other. See docs/api.md.
    ["Match", e && e.method
      ? (e.replayed
          ? `${METHOD_NAMES[e.method] || e.method} (replayed)`
          : `${METHOD_NAMES[e.method] || e.method}: distance ${e.distance} (0 = identical image; lower = closer)`)
      : null],
    // We have no reverse image search API. A subset was searched by hand and the
    // results are replayed. Evidence that looks live but is not would overstate
    // what this tool does, so it is labelled wherever it appears.
    ["How this was obtained", e?.replayed
      ? "Recorded earlier by a person, replayed — not a live search"
      : e ? "Checked live when you clicked" : null],
    // Hashing recovers mirrored and rotated copies, and when it does the image
    // shown here visibly differs from the one the user right-clicked. Saying so
    // explains the difference instead of looking like a mistake.
    ["Orientation", e?.orientation
      ? `The earlier copy is ${e.orientation.replace(/_/g, " ")} relative to this post, so it may look different`
      : e ? "Same as the post" : null],
    ["Earliest caption", e?.caption],
    ["Attested context", a ? `${a.description} — ${a.location ?? ""}, ${a.date ?? ""}` : "None"],
    ["Attested by", a ? `${a.source} (${a.evidence_type})` : null],
    ["Other candidates", String(result.candidates?.length ?? 0)],
    // "Looked and found nothing" and "could not look" share the tier no_evidence but mean
    // different things, so the two lists are shown apart and never merged.
    ["Checks that ran", looked.join(", ") || "none"],
    ["Checks that could not run", failed.join(", ") || "none"],
  ]);
  raw.textContent = JSON.stringify(result, null, 2);
}

// found | nothing_found (checks ran, no hit) | could_not_look (no check could run)
function verdict(result) {
  if (!result) return null;
  if (result.earliest_known_appearance || result.attested_context) return "found";
  const failed = result.probes_failed || [];
  const looked = (result.probes_run || []).filter((p) => !failed.includes(p));
  return looked.length === 0 ? "could_not_look" : "nothing_found";
}

const METHOD_NAMES = {
  phash: "pHash", pdq: "PDQ", crop_segments: "crop segments",
  google_lens: "Google Lens", bing_visual: "Bing Visual Search",
  yandex: "Yandex", tineye: "TinEye",
};

chrome.storage.session.get(null).then(render);
chrome.storage.onChanged.addListener((_changes, area) => {
  if (area === "session") chrome.storage.session.get(null).then(render);
});