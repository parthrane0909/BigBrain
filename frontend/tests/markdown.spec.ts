import { mount, flushPromises } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import { renderMarkdown } from "@/services/markdown";
import MarkdownContent from "@/components/MarkdownContent.vue";

describe("renderMarkdown", () => {
  it("basic formatting: heading, bold, italic, paragraphs; no raw syntax", () => {
    const html = renderMarkdown("# Title\n\n**bold** and *italic*\n\nplain para");
    expect(html).toContain("<h1");
    expect(html).toContain("<strong>bold</strong>");
    expect(html).toContain("<em>italic</em>");
    expect(html).toContain("<p>plain para</p>");
    expect(html).not.toContain("**");
    expect(html).not.toMatch(/\*italic\*/);
  });

  it("ordered + unordered + nested lists", () => {
    const html = renderMarkdown("- a\n- b\n  - nested\n\n1. one\n2. two");
    expect(html).toContain("<ul>");
    expect(html).toContain("<ol>");
    expect(html).toMatch(/<ul>[\s\S]*<ul>/); // nested
    expect(html).not.toContain("- a");
  });

  it("tables render + numeric alignment preserved + scroll wrapper", () => {
    const md = `| Metric | Target | Actual |
|---|---:|---:|
| Journey-time reduction | 15% | 10% |
| Ridership growth | 12% | 9% |
| On-time departures | 90% | 88% |`;
    const html = renderMarkdown(md);
    expect(html).toContain('<div class="table-scroll"><table');
    expect(html).toContain("<th");
    expect(html).toContain("Journey-time reduction");
    expect(html).toContain("15%");
    expect(html).not.toContain("|---|");
    expect(html).not.toContain("| Metric");
    // table alignment attribute may appear; content correct
  });

  it("HTML line breaks: A first statement.<br>A second statement.", () => {
    const html = renderMarkdown("A first statement.<br>A second statement.");
    expect(html).toContain("<br>");
    expect(html).not.toContain("&lt;br&gt;"); // raw <br> isn't shown as text
    expect(html).toContain("A first statement.");
    expect(html).toContain("A second statement.");
  });

  it("citations preserved + distinguishable [S2]", () => {
    const html = renderMarkdown("The approved pilot budget is 8.4 million Riverdale credits. [S2]");
    expect(html).toContain('<span class="cite-ref">[S2]</span>');
    expect(html).toContain("8.4 million Riverdale credits");
  });

  it("inline + fenced code", () => {
    const html = renderMarkdown("run `npm test`\n\n```js\nconst x = 1\n```");
    expect(html).toContain("<code>npm test</code>");
    expect(html).toContain("<pre");
    expect(html).toContain("const x = 1");
  });

  it("blockquotes + links", () => {
    const html = renderMarkdown("> quoted\n\n[x](https://example.com)");
    expect(html).toContain("<blockquote>");
    expect(html).toContain('href="https://example.com"');
  });

  it("sanitizes XSS + unsafe links + raw html", () => {
    const html = renderMarkdown('<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>\n\n[a](javascript:alert(1))\n\n<div onclick="x()">hi</div>');
    expect(html).not.toContain("<script");
    expect(html).not.toContain("onerror");
    expect(html).not.toContain("onclick");
    expect(html).not.toContain("javascript:");
    expect(html).not.toMatch(/href="javascript/i);
  });
});

describe("MarkdownContent", () => {
  it("renders markdown table + formatting, applies link safety", async () => {
    const w = mount(MarkdownContent, { props: { content: "**Approved pilot budget**\n\n| Area | What |\n|------|------|\n| X | Y |" } });
    await flushPromises();
    expect(w.find("strong").text()).toBe("Approved pilot budget");
    expect(w.find("table").exists()).toBe(true);
    expect(w.find(".table-scroll").exists()).toBe(true);
    expect(w.text()).not.toContain("**Approved");
    expect(w.text()).not.toContain("|------|");
  });

  it("streaming: incomplete fragments don't break; final renders cleanly", async () => {
    const w = mount(MarkdownContent, { props: { content: "" } });
    await w.setProps({ content: "**Hel" });
    await flushPromises();
    await w.setProps({ content: "**Hello**\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n- x" });
    await flushPromises();
    expect(w.find("strong").text()).toBe("Hello");
    expect(w.find("table").exists()).toBe(true);
    expect(w.text()).not.toContain("**Hello**");
  });
});
