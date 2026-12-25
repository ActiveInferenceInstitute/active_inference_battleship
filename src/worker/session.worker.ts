import { createSession, importSession, type Session } from "../core/session";
import type { CompiledModel } from "../model/schema";

export type SessionRequest =
  | {
      readonly type: "create";
      readonly model: CompiledModel;
      readonly seed: number;
      readonly count: number;
    }
  | { readonly type: "import"; readonly model: CompiledModel; readonly text: string };
export type SessionResponse =
  { readonly ok: true; readonly session: Session } | { readonly ok: false; readonly error: string };

function requestType(request: unknown): unknown {
  if (typeof request === "object" && request !== null && "type" in request)
    return request.type;
  return undefined;
}

export function sessionResponse(request: SessionRequest): SessionResponse {
  try {
    let session: Session;
    switch (request.type) {
      case "create":
        session = createSession(request.model, request.seed, request.count);
        break;
      case "import":
        session = importSession(request.text, request.model);
        break;
      default:
        return {
          ok: false,
          error: `Unknown session request type: ${String(requestType(request))}`,
        };
    }
    return { ok: true, session };
  } catch (cause) {
    return { ok: false, error: cause instanceof Error ? cause.message : String(cause) };
  }
}

if (typeof self !== "undefined" && typeof self.addEventListener === "function") {
  self.addEventListener("message", (event: MessageEvent<SessionRequest>) => {
    self.postMessage(sessionResponse(event.data));
  });
}
