import { describe, expect, it } from "vitest";
import { can, hasAny } from "./permissions";
import { titleCase } from "./format";

describe("permissions", () => {
  const user = { is_superuser: false, permissions: ["document.view", "document.create"] };

  it("grants listed permissions", () => {
    expect(can(user, "document.view")).toBe(true);
    expect(can(user, "document.approve")).toBe(false);
  });

  it("grants everything to superusers", () => {
    expect(can({ is_superuser: true, permissions: [] }, "system.configure")).toBe(true);
  });

  it("denies anonymous users", () => {
    expect(can(null, "document.view")).toBe(false);
  });

  it("checks any-of permission sets", () => {
    expect(hasAny(user, ["audit.view", "document.create"])).toBe(true);
    expect(hasAny(user, ["audit.view", "system.configure"])).toBe(false);
  });
});

describe("format helpers", () => {
  it("converts status codes to labels", () => {
    expect(titleCase("pending_approval")).toBe("Pending Approval");
  });
});
