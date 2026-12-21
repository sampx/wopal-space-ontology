import { describe, it, expect } from "vitest";
import type { OpenCodeSession } from "./types.js";

describe("OpenCodeSession", () => {
  it("has optional summarize method with correct signature", () => {
    const session: OpenCodeSession = {
      get: async () => undefined,
      messages: async () => undefined,
      promptAsync: async () => undefined,
      abort: async () => undefined,
      update: async () => undefined,
      // summarize omitted — should be valid (optional)
    };

    // Optional: summarize may be undefined
    expect(session.summarize).toBeUndefined();
  });

  it("accepts summarize with SDK-compatible parameters", async () => {
    let capturedArgs: unknown = null;

    const session: OpenCodeSession = {
      get: async () => undefined,
      messages: async () => undefined,
      promptAsync: async () => undefined,
      abort: async () => undefined,
      update: async () => undefined,
      summarize: async (args) => {
        capturedArgs = args;
        return { status: "ok" };
      },
    };

    const result = await session.summarize!({
      path: { id: "ses_abc123" },
      body: { providerID: "anthropic", modelID: "claude-sonnet-4-20250514" },
    });

    expect(result).toEqual({ status: "ok" });
    expect(capturedArgs).toEqual({
      path: { id: "ses_abc123" },
      body: { providerID: "anthropic", modelID: "claude-sonnet-4-20250514" },
    });
  });

  it("accepts inherited execution parameters and outer error option", async () => {
    const promptAsync = async (args: Parameters<OpenCodeSession["promptAsync"]>[0]) => args;
    const summarize = async (args: Parameters<NonNullable<OpenCodeSession["summarize"]>>[0]) => args;
    expect(await promptAsync({
      path: { id: "ses_target" }, body: { parts: [] }, throwOnError: true,
    })).toEqual({ path: { id: "ses_target" }, body: { parts: [] }, throwOnError: true });
    expect(await summarize({
      path: { id: "ses_target" }, body: { auto: false }, throwOnError: true,
    })).toEqual({ path: { id: "ses_target" }, body: { auto: false }, throwOnError: true });
  });

  it("accepts summarize with optional query parameter", async () => {
    let capturedArgs: unknown = null;

    const session: OpenCodeSession = {
      get: async () => undefined,
      messages: async () => undefined,
      promptAsync: async () => undefined,
      abort: async () => undefined,
      update: async () => undefined,
      summarize: async (args) => {
        capturedArgs = args;
        return undefined;
      },
    };

    await session.summarize!({
      path: { id: "ses_abc123" },
      body: { providerID: "anthropic", modelID: "claude-sonnet-4-20250514" },
      query: { directory: "/workspace" },
    });

    expect(capturedArgs).toEqual({
      path: { id: "ses_abc123" },
      body: { providerID: "anthropic", modelID: "claude-sonnet-4-20250514" },
      query: { directory: "/workspace" },
    });
  });
});
