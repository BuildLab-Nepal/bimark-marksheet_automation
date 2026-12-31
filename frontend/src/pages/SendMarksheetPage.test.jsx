import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";

import SendMarksheetPage from "./SendMarksheetPage";


vi.mock("../api/client", () => ({ previewMarksheets: vi.fn(), sendPreparedMarksheets: vi.fn(), downloadLog: vi.fn(), downloadFile: vi.fn() }));


test("renders marksheet-specific compose fields and workbook guidance", () => {
  const html = renderToStaticMarkup(<SendMarksheetPage user={{ username: "staff" }} onLogout={() => {}} onChangeWorkflow={() => {}} />);
  expect(html).toContain("Generate and email student marksheets");
  expect(html).toContain("Gmail App Password");
  expect(html).toContain("Dedicated marksheet workbook");
  expect(html).toContain("sheet named Marks");
  expect(html).toContain("{{ calculated result }}");
  expect(html).toContain("Next: Review Marksheets");
  expect(html).toContain("Download demo marksheet Excel");
});
