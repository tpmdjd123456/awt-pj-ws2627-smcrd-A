// Service worker: context menu → capture from page → verification service → side panel.
const CALL_SERVICE = true; // the service is real now (uvicorn on :8000). Set false to inspect the capture alone, without calling it.
const SERVICE_URL = "http://localhost:8000";
// Left over from the stub, which took ?empty=true to force a no-evidence reply.
// The real /verify ignores it. Keep false; to see the empty state, query an image
// that is not in the index — that is the honest way to produce it.
const USE_EMPTY_STUB = false;

const SUPPORTED_SITES = [
  "https://x.com/*",
  "https://twitter.com/*", // wasn't sure if the old adress should be added but here it is
  "https://www.instagram.com/*",
  "https://www.tiktok.com/*",
  "https://mastodon.social/*"
];

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "smcrd-check",
      title: "Check where this appeared before",
      // "page" too: Instagram and TikTok put invisible layers over their media, so Chrome often doesn't see an image or video under the cursor.
      contexts: ["image", "video", "page"],
      documentUrlPatterns: SUPPORTED_SITES,
    });
  });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== "smcrd-check" || !tab?.id) return;
  // Must run first and synchronously: opening the panel needs the user's click.
  chrome.sidePanel.open({ tabId: tab.id });
  console.log("[SMCRD] clicked media URL:", info.srcUrl ?? "(none — page context)"); //added console log 
  handleClick(info, tab);
});

async function handleClick(info, tab) {
  const capture = {
    platform: null,
    media_url: info.srcUrl || null,
    media_type: info.mediaType || null,
    video_poster: null,
    post_caption: null,
    post_author: null,
    post_author_name: null,
    post_date: null,
    post_date_source: null,
    post_url: null,
    page_url: info.pageUrl || null,
    capture_error: null,
    captured_at: new Date().toISOString(),
  };

  try {
    const fromPage = await chrome.tabs.sendMessage(
      tab.id,
      { type: "smcrd-capture" },
      { frameId: info.frameId ?? 0 }
    );
    if (fromPage?.found) {
      const { media_url, ...rest } = fromPage.data;
      Object.assign(capture, rest);
      // Prefer Chrome's own srcUrl; fall back to what the page found under the cursor.
      capture.media_url = capture.media_url || media_url || null;
      if (!capture.media_type) capture.media_type = fromPage.data.media_kind || null;
    } else {
      capture.capture_error = "No post found around the clicked media.";
    }
  } catch (e) {
    capture.capture_error =
      "Content script not reachable. Reload the tab after installing or reloading the extension.";
  }

  if (capture.media_url?.startsWith("blob:")) {
    capture.capture_error =
      (capture.capture_error ? capture.capture_error + " " : "") +
      (capture.video_poster
        ? "Video stream (blob:) can't be downloaded; the service checks the video thumbnail instead."
        : "Video stream (blob:) can't be downloaded and no thumbnail was found; see docs/video-blob.md.");
  }

  // What the service actually checks. It hashes images, so for any video (blob: or a real
  // .mp4 like on Mastodon) send the poster frame when there is one, and remember that we did.
  const isVideo = capture.media_type === "video" || capture.media_url?.startsWith("blob:");
  capture.checked_thumbnail = isVideo && !!capture.video_poster;
  capture.checked_url = capture.checked_thumbnail ? capture.video_poster : capture.media_url;

  // Change in media URL expiry
  capture.media_url_expires = mediaUrlExpiry(capture.media_url);
  console.log("[SMCRD] capture:", capture);

  if (!CALL_SERVICE) {
    await chrome.storage.session.set({ capture, result: null, status: "captured", error: null });
    return;
  }

  await chrome.storage.session.set({ capture, result: null, status: "loading", error: null });
  try {
    const url = `${SERVICE_URL}/verify${USE_EMPTY_STUB ? "?empty=true" : ""}`;
    const res = await fetch(url, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        // videos: the poster frame (see checked_thumbnail above); images: the image itself
        media_url: capture.checked_url,
        post_url: capture.post_url,
        post_caption: capture.post_caption,
        post_date: capture.post_date,
        post_author: capture.post_author,
        platform: capture.platform,
      }),
    });
    if (!res.ok) throw new Error(`Service answered ${res.status}`);
    await chrome.storage.session.set({ result: await res.json(), status: "done" });
  } catch (e) {
    await chrome.storage.session.set({
      status: "error",
      error: `Could not reach the service at ${SERVICE_URL} (${e.message}). Is uvicorn running?`,
    });
  }
}

// Instagram CDN: oe = hex Unix time. TikTok CDN: x-expires = Unix time.
function mediaUrlExpiry(url) {
  try {
    const p = new URL(url).searchParams;
    const oe = p.get("oe");
    if (oe && /^[0-9a-f]+$/i.test(oe)) return new Date(parseInt(oe, 16) * 1000).toISOString();
    const xe = p.get("x-expires");
    if (xe && /^\d+$/.test(xe)) return new Date(Number(xe) * 1000).toISOString();
  } catch {}
  return null;
}