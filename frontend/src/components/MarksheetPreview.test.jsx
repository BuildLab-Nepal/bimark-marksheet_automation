import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import MarksheetPreview from "./MarksheetPreview";


test("renders personalized email, marksheet, and verification status", () => {
  const html = renderToStaticMarkup(
    <MarksheetPreview
      preview={{
        branding: { institution_name: "Sample College", title: "Result Mid Term", student_id_label: "Roll Number", signatory: "Examination Department", logo_uri: "data:image/png;base64,bG9nbw==", signature_uri: "data:image/png;base64,c2ln" },
        sender_email: "results@example.com",
        subject: "Result for {{ student name }}",
        message: "Hello {{ student name }}, total {{ total }}.",
        signature: "Sample College",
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
          apu_number: "S001",
          student_name: "Asha",
          status: "NOT_SENT",
          error_message: "",
          marksheet_filename: "S001_Asha.pdf",
          values: { "student name": "Asha", total: "110" },
          marksheet: { student_name: "Asha", apu_number: "S001", semester: "1", intake: "Spring 2025", total: "110", result: "Pass", subjects: [{ name: "Computer Science", mark: "23" }] },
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
  expect(html).toContain("Roll Number:");
  expect(html).toContain("data:image/png;base64,bG9nbw==");
  expect(html).toContain("Computer Science");
  expect(html).toContain("S001_Asha.pdf");
  expect(html).toContain("Ready to send");
});
