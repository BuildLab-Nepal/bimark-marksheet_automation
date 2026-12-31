import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";

import SendNoticePage from "./SendNoticePage";


vi.mock("../api/client", () => ({ previewNotice: vi.fn(), sendNotice: vi.fn(), downloadLog: vi.fn(), downloadFile: vi.fn() }));


test("renders every required notice field and upload guidance", () => {
  const html = renderToStaticMarkup(<SendNoticePage user={{ username: "staff" }} onLogout={() => {}} />);
  expect(html).toContain("Sender email");
  expect(html).toContain("Gmail App Password");
  expect(html).toContain("Subject");
  expect(html).toContain("Message content");
  expect(html).toContain("Every column becomes a personalization variable");
  expect(html).toContain("{{ math marks }}");
  expect(html).toContain("Next: Review Notice");
  expect(html).toContain("Excel or CSV");
  expect(html).toContain("Download demo recipient Excel");
});
