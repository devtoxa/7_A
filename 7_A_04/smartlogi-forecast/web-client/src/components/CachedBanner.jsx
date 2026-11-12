/** 4회차: 저장된 값을 보여줄 때는 반드시 알립니다. 장애를 숨기지 않습니다. */
export default function CachedBanner({ basedOn }) {
  return (
    <div className="banner warn">
      AI 서버 연결이 원활하지 않아 {basedOn} 기준 저장된 예측을 표시합니다
    </div>
  );
}
