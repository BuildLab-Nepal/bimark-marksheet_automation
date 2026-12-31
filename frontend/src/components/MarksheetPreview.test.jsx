import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import MarksheetPreview from "./MarksheetPreview";


test("renders personalized email, marksheet, and verification status", () => {
  const html = renderToStaticMarkup(
    <MarksheetPreview
      preview={{
        sender_email: "results@gmail.com",
        subject: "Result for {{ student name }}",
        message: "Hello {{ student name }}, total {{ total }}.",
        signature: "Techspire College",
        file_name: "Marks.xlsx",
        available_variables: ["student name", "total"],
        prepared_count: 1,
        bulk_download_url: "/api/marksheets/1/download-pdfs/",
        sendable_count: 1,
        invalid_count: 0,
        duplicate_count: 0,
        rows: [{
          row_number: 2,
          recipient_email: "asha@example.com",
          apu_number: "NP001",
          student_name: "Asha",
          status: "NOT_SENT",
          error_message: "",
          marksheet_filename: "NP001_Asha.pdf",
          values: { "student name": "Asha", total: "110" },
          marksheet: { student_name: "Asha", apu_number: "NP001", semester: "1", intake: "Spring 2025", total: "110", result: "Pass", subjects: [{ name: "Python Programming", mark: "23" }] },
        }],
      }}
      sending={false}
      error=""
      onBack={() => {}}
      onConfirm={() => {}}
    />,
  );
  expect(html).toContain("Result for Asha");
  expect(html).toContain("Hello Asha, total 110");
  expect(html).toContain("Result Mid Term");
  expect(html).toContain("Python Programming");
  expect(html).toContain("NP001_Asha.pdf");
  expect(html).toContain("Ready to send");
});
