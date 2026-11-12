import { useEffect, useState } from "react";

/**
 * 4회차: 화면에는 언제나 세 가지 상태가 있습니다 — 로딩 · 성공 · 실패.
 * alive 표시로 '늦게 온 응답이 화면을 덮는' 문제(레이스 컨디션)를 막습니다.
 */
export function useAsync(fn, deps = []) {
  const [state, setState] = useState({ status: "loading" });

  useEffect(() => {
    let alive = true;
    setState({ status: "loading" });

    fn()
      .then((data) => alive && setState({ status: "success", data }))
      .catch((error) => alive && setState({ status: "error", error }));

    return () => {
      alive = false;      // 정리 함수
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return state;
}
