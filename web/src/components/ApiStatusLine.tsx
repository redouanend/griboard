"use client";

import { useEffect, useState } from "react";

import { type ApiStatus, fetchApiStatus, statusLabel } from "@/lib/api";

export function ApiStatusLine() {
  const [status, setStatus] = useState<ApiStatus>("loading");

  useEffect(() => {
    let active = true;
    fetchApiStatus().then((next) => {
      if (active) setStatus(next);
    });
    return () => {
      active = false;
    };
  }, []);

  return (
    <p className="api-status" data-status={status} role="status">
      {statusLabel(status)}
    </p>
  );
}
