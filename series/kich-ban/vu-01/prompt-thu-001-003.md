# Prompt dựng thử · Tập 1 · Cảnh 001–003

> Dùng cho pipeline AIFilm (Flux dev vẽ khung 1280×720 → Wan 2.2 TI2V 5B, 832×480, 24 fps, 121 khung ≈ 5 giây). Cấu trúc Ai → Làm gì → Ở đâu → Với ai. Không dùng PuLID: cả 3 cảnh không lộ mặt nhân vật. [CHỜ DUYỆT]

**Phong cách chung (gắn cuối mọi prompt khung hình):**
- VI: bán thực, điện ảnh, đêm, ánh đèn huỳnh quang xanh lạnh, bóng tối sâu, hạt phim, 16:9, không chữ.
- EN: `semi-realistic cinematic style, night, cold greenish fluorescent light, deep shadows, film grain, 16:9, no text`

**Negative chung:** `text, watermark, subtitles, Chinese characters, logo, extra limbs, extra fingers, deformed hands, cartoon, anime, 3d render, blurry, camera shake`

**Bối cảnh chung (tiệm xăm tan hoang):**
- VI: một tiệm xăm nhỏ thập niên 90 ở cổ đô Trung Hoa, ban đêm, tan hoang: tủ kính vỡ, mảnh kính và lọ mực đổ lăn lóc trên nền xi măng trần, tường dán tranh mẫu hình xăm hổ, rồng đã ngả vàng, ghế xăm bọc da đỏ nứt.
- EN: `inside a wrecked small 1990s tattoo parlor in an old Chinese city at night: shattered glass display case, glass shards and spilled ink bottles on the bare concrete floor, yellowed tattoo flash posters of tigers and dragons on the walls, a cracked red leather tattoo chair`

---

## 001 · 5s · Đặc tả: bóng đèn đung đưa

- **Ai:** một bóng đèn tuýp huỳnh quang đứt một đầu dây.
- **Làm gì:** treo lơ lửng bằng một sợi dây, nghiêng, đung đưa, chớp tắt.
- **Ở đâu:** trần tiệm xăm tan hoang (bối cảnh chung); bên dưới mảnh kính trên nền lấp lánh.
- **Với ai:** không có người.

**Khung hình (EN):**
`Extreme close-up of a broken fluorescent tube light hanging from the ceiling by a single wire, tilted and swinging, its glow flickering, inside a wrecked small 1990s tattoo parlor in an old Chinese city at night: below it, glass shards and spilled ink bottles glitter on the bare concrete floor, yellowed tattoo flash posters on the walls, no people. Semi-realistic cinematic style, night, cold greenish fluorescent light, deep shadows, film grain, 16:9, no text`

**Chuyển động (Wan, EN):**
`The broken fluorescent tube swings slowly back and forth on its single wire and flickers on and off; each time it lights up, the glass shards on the floor glint. Static camera, no camera movement.`

---

## 002 · 6s · Trung, góc thấp: bóp cổ gã cao gầy

- **Ai:** gã đàn ông cao gầy khoảng 30 tuổi, mặt dài, gò má cao, mũi khoằm, sơ mi dài tay xắn một bên (giữa khung).
- **Làm gì:** bị bóp cổ nhấc bổng khỏi mặt đất, hai chân đạp loạn, hai tay cào vào cánh tay đang bóp cổ mình; trên cẳng tay trần có hình xăm con chim mỏ quặp, đầu mọc sừng, máu rỉ ra từ mắt con chim.
- **Ở đâu:** giữa tiệm xăm tan hoang (bối cảnh chung), đèn tuýp chớp phía trên.
- **Với ai:** một chàng trai cởi trần, vai rộng, đứng nghiêng ở mép trái khung, mặt chìm trong bóng tối không thấy rõ, cánh tay phải duỗi thẳng bóp cổ gã.

**Khung hình (EN):**
`Low-angle medium shot. A tall, gaunt man in his thirties with a long face, high cheekbones and a hooked nose, wearing a long-sleeved shirt with one sleeve rolled up, is lifted off the floor by the throat, his legs kicking in the air and both hands clawing at the arm that holds him; on his bare forearm is a tattoo of a hook-beaked bird with a single horn on its head, blood seeping from the bird's eye. Inside a wrecked small 1990s tattoo parlor in an old Chinese city at night, glass shards on the bare concrete floor, a flickering fluorescent tube above. On the left edge of the frame, a broad-shouldered shirtless young man stands in profile, his face hidden in deep shadow, his right arm stretched straight out gripping the tall man's throat. Semi-realistic cinematic style, night, cold greenish fluorescent light, deep shadows, film grain, 16:9, no text`

**Chuyển động (Wan, EN):**
`The lifted man kicks and struggles, his feet dangling above the floor, his hands clawing at the arm; the shirtless young man's arm stays perfectly still and steady; the fluorescent light above flickers. Static camera, low angle, no camera movement.`

---

## 003 · 5s · Cận: gương mặt bị xoá

- **Ai:** chàng trai cởi trần, vai rộng, đầu húi cua.
- **Làm gì:** mặt hướng thẳng vào máy; chỗ mắt, mũi, miệng chỉ là một mảng da trơn nhẵn, không có nét mặt nào, như bị ai cầm giẻ xoá đi.
- **Ở đâu:** trong tiệm xăm tan hoang (bối cảnh chung, nhoè phía sau), ánh đèn tuýp chớp hắt từ trên xuống.
- **Với ai:** không ai khác trong khung.

**Khung hình (EN):**
`Close-up portrait of a broad-shouldered shirtless young man with a buzz cut, facing the camera; where his eyes, nose and mouth should be there is only a smooth, blank, featureless surface of skin, as if his face had been wiped away with a cloth. Inside a wrecked small 1990s tattoo parlor in an old Chinese city at night, the background blurred, harsh flickering fluorescent light from above. No other people. Semi-realistic cinematic style, night, cold greenish fluorescent light, deep shadows, film grain, 16:9, no text, unsettling atmosphere`

**Chuyển động (Wan, EN):**
`The young man stands completely still; the smooth featureless face very slowly tilts toward the camera; the flickering light pulses across the blank skin. Static camera, no camera movement.`

**Negative thêm cho 003:** `eyes, nose, mouth, lips, eyebrows, mask`
