export default function ErrorBox({ message }) {
  return (
    <div className="error-box">
      <strong>예측을 불러오지 못했습니다</strong>
      <p>{message}</p>      {/* 서버가 준 문구를 그대로 보여줍니다 */}
    </div>
  );
}
