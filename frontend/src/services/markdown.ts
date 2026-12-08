// Safe Markdown rendering for AI responses. GFM + breaks. Sanitized. No raw HTML injection.
import DOMPurify from "dompurify";
import { marked } from "marked";

marked.setOptions({ gfm: true, breaks: true });

// Safe link handling: no unsafe protocols; external links rel/target applied post-sanitize.
const SAFE_URI =
  /^(?:(?:(?:f|ht)tps?|mailto|tel|callto|sms|cid|xmpp):|[^a-z]|[a-z+.\-]+(?:[^a-z+.\-:]|$))/i;

export function renderMarkdown(source: string): string {
  const raw = marked.parse(source ?? "", { async: false }) as string;

  const clean = DOMPurify.sanitize(raw, {
    USE_PROFILES: { html: true },
    ADD_ATTR: ["target", "rel"],
    ALLOWED_URI_REGEXP: SAFE_URI,
    // no scripts/styles/forms; DOMPurify strips unsafe links + event handlers
  });

  // Wrap tables for responsive horizontal scroll; wrap in-document.
  const wrapped = clean.replace(/<table(\s[^>]*)?>/gi, '<div class="table-scroll"><table$1>').replace(/<\/table>/gi, "</table></div>");

  // Render citation markers [S1],[S2]… as distinguishable spans (content preserved verbatim inside).
  return wrapped.replace(/\[(S\d+)\]/g, '<span class="cite-ref">[$1]</span>');
}

export function applyLinkSafety(root: HTMLElement): void {
  root.querySelectorAll("a").forEach((a) => {
    const href = a.getAttribute("href") ?? "";
    if (!SAFE_URI.test(href)) { a.removeAttribute("href"); return; }
    if (/^https?:\/\//i.test(href)) {
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener noreferrer");
    }
  });
}
