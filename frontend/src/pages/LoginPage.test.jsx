import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";

import LoginPage from "./LoginPage";


vi.mock("../api/client", () => ({ login: vi.fn() }));


test("renders the staff login fields and clear action", () => {
  const html = renderToStaticMarkup(<LoginPage onLogin={() => {}} />);
  expect(html).toContain("School staff portal");
  expect(html).toContain("Username");
  expect(html).toContain("Password");
  expect(html).toContain("Login");
});
