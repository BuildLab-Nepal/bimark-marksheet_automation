import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import NoticePreview from "./NoticePreview";


test("renders the delivered message and recipient verification statuses", () => {
  const html = renderToStaticMarkup(
    <NoticePreview
      preview={{
        sender_email: "school@example.com",
        subject: "Result for {{ name }}",
        message: "Hello {{ name }}, your math mark is {{ math marks }}.",
        signature: "Regards, {{ class }} teacher",
        file_name: "students.csv",
        available_variables: ["email", "name", "math marks", "class"],
        used_variables: ["name", "math marks", "class"],
        total_count: 3,
        sendable_count: 1,
        invalid_count: 1,
        duplicate_count: 1,
        rows: [
          { row_number: 2, recipient_email: "one@example.com", status: "NOT_SENT", error_message: "", values: { email: "one@example.com", name: "Asha", "math marks": "95", class: "10A" } },
          { row_number: 3, recipient_email: "bad", status: "INVALID", error_message: "Invalid email address.", values: { email: "bad", name: "Bad Row", "math marks": "", class: "10A" } },
          { row_number: 4, recipient_email: "one@example.com", status: "DUPLICATE", error_message: "Duplicate email address.", values: { email: "one@example.com", name: "Duplicate", "math marks": "95", class: "10A" } },
        ],
      }}
      sending={false}
      error=""
      onBack={() => {}}
      onConfirm={() => {}}
    />,
  );

  expect(html).toContain("Result for Asha");
  expect(html).toContain("your math mark is 95");
  expect(html).toContain("{{ math marks }}");
  expect(html).toContain("Ready to send");
  expect(html).toContain("Invalid");
  expect(html).toContain("Duplicate");
  expect(html).toContain("Confirm and Send");
});
