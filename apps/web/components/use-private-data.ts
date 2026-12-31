"use client";

import { useCallback, useEffect, useState } from "react";

import { ApiError } from "@/lib/api";
import { reloadTo } from "@/lib/navigate";
import { withNext } from "@/lib/paths";

/** Wczytuje dane konta. Bez ważnej sesji przechodzi do logowania i wraca na tę stronę. */
export function usePrivateData<T>(load: (signal: AbortSignal) => Promise<T>, path: string) {
  const [data, setData] = useState<T>();
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).then(
      (loaded) => {
        if (!controller.signal.aborted) setData(loaded);
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.kind === "unauthorized") {
          reloadTo(withNext("/logowanie", path));
        } else setFailed(true);
      },
    );
    return () => controller.abort();
  }, [load, path, attempt]);

  const reload = useCallback(() => {
    setFailed(false);
    setAttempt((value) => value + 1);
  }, []);
  return { data, failed, reload };
}
