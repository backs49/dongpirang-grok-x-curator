"""워크스페이스 전용 문구 — 한국어/영어/일본어를 한 매핑에 모은다.

i18n.py 의 dict-of-dicts 모양을 그대로 따른다. 나중에 두 사전을 합칠 때
기계적으로 옮길 수 있어야 하기 때문이다. 여기 없는 키는 기존 i18n 사전으로
위임하므로, 레거시 Streamlit 앱과 공유하는 문구는 복사하지 않는다.

언어는 Streamlit 세션이 아니라 NiceGUI 사용자 스토리지에서 읽는다.
"""

from __future__ import annotations

from nicegui import app

from i18n import normalize_language, translate


DEFAULT_LANGUAGE = "ko"

# 설정 다이얼로그의 언어 선택지. i18n.LANGUAGES 와 같은 순서/표기를 쓴다.
LANGUAGE_OPTIONS = {"ko": "한국어", "en": "English", "ja": "日本語"}

_W = {
    # ─── 하단 내비게이션 ───
    "nav_assist": {
        "ko": "내 글",
        "en": "Mine",
        "ja": "自分の言葉",
    },
    "nav_create": {
        "ko": "만들기",
        "en": "Create",
        "ja": "作成",
    },
    "nav_polish": {
        "ko": "다듬기",
        "en": "Polish",
        "ja": "推敲",
    },
    "nav_publish": {
        "ko": "발행",
        "en": "Publish",
        "ja": "公開",
    },

    # ─── 영역 안내문 ───
    "assist_hint": {
        "ko": "내가 쓴 말을 거든다. AI는 맞춤법과 리듬만 손보고, 없는 얘기는 넣지 않는다.",
        "en": "Help with what you already wrote. AI only fixes spelling and rhythm and adds nothing new.",
        "ja": "自分で書いた言葉を手伝う。AIは表記とリズムだけ整え、ないことは足さない。",
    },
    "assist_empty": {
        "ko": "아직 준비 중이다.",
        "en": "Coming soon.",
        "ja": "準備中。",
    },
    "create_hint": {
        "ko": "주제 한 줄이면 방향 세 개를 받고, 그중 하나로 포스트 한 편을 쓴다.",
        "en": "One line of topic gives three directions; pick one and write a single post.",
        "ja": "テーマを一行書けば方向を3つ受け取り、その1つでポストを1本書く。",
    },
    "polish_hint": {
        "ko": "이미 써 둔 포스트를 x-algorithm 기준으로 다듬는다.",
        "en": "Rework a post you already wrote against x-algorithm scoring.",
        "ja": "すでに書いたポストを x-algorithm の基準で磨き直す。",
    },
    "publish_hint": {
        "ko": "초안, 예약, 발행 기록을 한 화면에서 본다.",
        "en": "See drafts, schedules, and publishing history in one place.",
        "ja": "下書き・予約・公開履歴を一画面で見る。",
    },

    # ─── 만들기: 주제 한 줄 ───
    "create_topic_label": {
        "ko": "무엇에 대해 쓸까",
        "en": "What are you writing about?",
        "ja": "何について書く?",
    },
    "create_topic_placeholder": {
        "ko": "주제 한 줄. 예) 배포 실수로 배운 것",
        "en": "One line. e.g. what a bad deploy taught me",
        "ja": "テーマを一行。例) デプロイ失敗から学んだこと",
    },
    "create_topic_required": {
        "ko": "주제 한 줄을 먼저 적는다.",
        "en": "Write one line of topic first.",
        "ja": "まずテーマを一行書く。",
    },
    "create_type_memo": {
        "ko": "메모로 쓰기",
        "en": "From a note",
        "ja": "メモから書く",
    },
    "create_memo_help": {
        "ko": "겪은 일이나 생각을 한두 줄 적는다. 예: 호주전 이겨서 잠이 안 옴. '더 보기'가 붙는 긴 글(한글 140자 이상)을 원하면 실제 있었던 일을 3개 이상 적는다. 분량은 메모 내용만큼 나온다.",
        "en": "Jot down what happened or what you think, in a line or two. For a long post that folds behind 'Show more', write down at least three things that actually happened. Length follows what the note contains.",
        "ja": "起きたことや考えを一、二行で書く。「もっと見る」が付く長文にしたいなら、実際にあったことを3つ以上書く。分量はメモの中身の分だけになる。",
    },
    "create_memo_cta": {
        "ko": "내 말투로 5개 쓰기",
        "en": "Write five in my voice",
        "ja": "自分の口調で5つ書く",
    },
    "create_memo_title": {
        "ko": "내 말투 초안 5개",
        "en": "Five drafts in your voice",
        "ja": "自分の口調の下書き5つ",
    },
    "create_memo_hint": {
        "ko": "메모에 없는 내용은 넣지 않았다. 마음에 드는 걸 골라 다듬는다.",
        "en": "Nothing outside your note was added. Pick one and polish it.",
        "ja": "メモにない内容は入れていない。気に入ったものを選んで整える。",
    },
    "create_memo_select": {
        "ko": "이걸로 다듬기",
        "en": "Edit this one",
        "ja": "これを整える",
    },
    "create_type_ideas": {
        "ko": "일반 아이디어",
        "en": "Regular idea",
        "ja": "通常アイデア",
    },
    "create_type_grounded": {
        "ko": "근거 기반 팁",
        "en": "Source-backed tip",
        "ja": "根拠付きヒント",
    },
    "create_options": {
        "ko": "옵션",
        "en": "Options",
        "ja": "オプション",
    },
    "create_length_auto": {
        "ko": "자동",
        "en": "Auto",
        "ja": "自動",
    },
    "create_grounded_cta": {
        "ko": "근거 찾아 정리하기",
        "en": "Research and summarize",
        "ja": "根拠を調べてまとめる",
    },
    "create_grounded_help": {
        "ko": "제도·정책 이름만 넣으면 공식 자료를 찾아 대상·금액·신청 방법·놓치기 쉬운 점을 한 편으로 정리한다. 4~5분 걸린다.",
        "en": "Enter just the program or policy name. It finds official sources and summarizes who qualifies, how much, how to apply and what people miss. Takes 4–5 minutes.",
        "ja": "制度・政策の名前だけ入れれば、公式資料を探して対象・金額・申請方法・見落としやすい点を1本にまとめる。4〜5分かかる。",
    },
    "create_directions_cta": {
        "ko": "방향 3개 보기",
        "en": "See three directions",
        "ja": "方向を3つ見る",
    },
    # ─── 만들기: 방향 카드 ───
    "create_directions_title": {
        "ko": "방향 3개",
        "en": "Three directions",
        "ja": "3つの方向",
    },
    "create_directions_hint": {
        "ko": "하나만 고른다. 고른 방향으로만 한 편을 쓴다.",
        "en": "Pick one. Only that direction becomes a post.",
        "ja": "1つだけ選ぶ。選んだ方向だけを1本にする。",
    },
    "create_field_angle": {
        "ko": "각도",
        "en": "Angle",
        "ja": "角度",
    },
    "create_field_core": {
        "ko": "핵심",
        "en": "Core",
        "ja": "核",
    },
    "create_direction_select": {
        "ko": "이 방향으로 쓰기",
        "en": "Write this one",
        "ja": "この方向で書く",
    },

    # ─── 내 글: 답글 → 원글 ───
    "reply_promote_title": {
        "ko": "반응 좋았던 내 답글",
        "en": "My replies that drew engagement",
        "ja": "反応がよかった自分の返信",
    },
    "reply_promote_hint": {
        "ko": "내가 단 답글을 원글로 옮긴다. 내 문장은 그대로 두고 맥락 한 줄만 보탠다.",
        "en": "Turn a reply into a standalone post. Keep your wording and add just one line of context.",
        "ja": "自分の返信を単独の投稿にする。自分の言葉はそのままに、文脈を一行だけ足す。",
    },
    "reply_promote_empty": {
        "ko": "최근 {days}일 안에 옮길 만한 답글이 없다.",
        "en": "No eligible replies from the past {days} days.",
        "ja": "直近{days}日間に投稿にできる返信はない。",
    },
    "reply_promote_archive_at": {
        "ko": "기준: {at}",
        "en": "As of {at}",
        "ja": "{at}時点",
    },
    "reply_promote_metrics": {
        "ko": "노출 {impressions} · 좋아요 {likes} · 답글 {replies}",
        "en": "{impressions} views · {likes} likes · {replies} replies",
        "ja": "表示 {impressions} · いいね {likes} · 返信 {replies}",
    },
    "reply_promote_make": {
        "ko": "원글로 만들기",
        "en": "Turn into a post",
        "ja": "投稿にする",
    },
    "reply_promote_original_label": {
        "ko": "내 답글 그대로",
        "en": "My original reply",
        "ja": "返信の原文",
    },
    "reply_promote_ai_label": {
        "ko": "맥락을 보탠 글",
        "en": "Post with context",
        "ja": "文脈を足した投稿",
    },
    "reply_promote_fallback_notice": {
        "ko": "AI가 답글에 없던 내용({detail})을 넣어서 답글 그대로 두었다.",
        "en": "AI added material beyond your reply ({detail}), so your original reply was kept.",
        "ja": "AIが返信にない内容（{detail}）を足したため、原文を残した。",
    },
    "reply_promote_fallback_length": {
        "ko": "길이 초과",
        "en": "too much added text",
        "ja": "加筆が長すぎる",
    },
    "reply_promote_fallback_words": {
        "ko": "새 표현이 너무 많음",
        "en": "too many new words",
        "ja": "新しい表現が多すぎる",
    },
    "reply_promote_skip_notice": {
        "ko": "AI는 원글 없이 뜻이 안 통한다고 봤다: {reason}. 올릴지는 직접 정한다.",
        "en": "AI flagged that the reply needs the parent post to make sense ({reason}). You can decide whether to post it.",
        "ja": "AIは元の投稿がないと意味が伝わらないと判断した（{reason}）。投稿するかは自分で決める。",
    },
    "reply_promote_pick": {
        "ko": "이걸로 초안",
        "en": "Save this draft",
        "ja": "この内容で下書き",
    },
    "reply_promote_saved": {
        "ko": "초안으로 넣었다. 발행은 승인해야 나간다.",
        "en": "Saved as a draft. Publishing requires approval.",
        "ja": "下書きに保存した。公開には承認が必要。",
    },
    "reply_promote_already": {
        "ko": "이 답글은 이미 초안이 있다.",
        "en": "This reply already has a draft.",
        "ja": "この返信の下書きはすでにある。",
    },

    # ─── 다듬기: 원문 입력 ───
    "polish_input_label": {
        "ko": "다듬을 포스트",
        "en": "Post to rework",
        "ja": "磨き直すポスト",
    },
    "polish_input_placeholder": {
        "ko": "이미 써 둔 포스트 원문을 붙여넣는다.",
        "en": "Paste a post you already wrote.",
        "ja": "すでに書いたポストの原文を貼り付ける。",
    },
    "polish_input_required": {
        "ko": "다듬을 원문을 먼저 붙여넣는다.",
        "en": "Paste the original post first.",
        "ja": "まず原文を貼り付ける。",
    },
    "polish_submit_cta": {
        "ko": "다듬기 시작",
        "en": "Start optimizing",
        "ja": "推敲を始める",
    },

    # ─── 다듬기: 결과 ───
    "polish_result_title": {
        "ko": "다듬은 결과",
        "en": "Optimized result",
        "ja": "磨き直した結果",
    },
    "polish_open_editor": {
        "ko": "에디터에서 계속 고치기",
        "en": "Continue in the editor",
        "ja": "エディタで編集を続ける",
    },

    # ─── 작업 상태 ───
    "job_queued": {
        "ko": "차례를 기다린다.",
        "en": "Waiting in line.",
        "ja": "順番を待っている。",
    },
    "job_running": {
        "ko": "쓰는 중이다. 화면을 닫아도 계속된다.",
        "en": "Working. It keeps going even if you close this.",
        "ja": "作成中。画面を閉じても続く。",
    },
    "job_missing": {
        "ko": "저장된 작업을 찾을 수 없다.",
        "en": "That saved job is gone.",
        "ja": "保存された処理が見つからない。",
    },
    "job_failed": {
        "ko": "만들지 못했다.",
        "en": "It could not be created.",
        "ja": "作成できなかった。",
    },
    "job_failed_detail": {
        "ko": "만들지 못했다: {detail}",
        "en": "It could not be created: {detail}",
        "ja": "作成できなかった: {detail}",
    },
    "job_retry": {
        "ko": "다시 시도",
        "en": "Try again",
        "ja": "再試行",
    },
    "invalid_directions": {
        "ko": "방향 카드 3장을 제대로 받지 못했다. 주제를 조금 더 구체적으로 적고 다시 시도한다.",
        "en": "The three direction cards came back malformed. Make the topic more specific and try again.",
        "ja": "方向カード3枚を正しく受け取れなかった。テーマをもう少し具体的にして再試行する。",
    },
    "invalid_direction": {
        "ko": "고른 방향이 온전하지 않다. 카드를 다시 받아 고른다.",
        "en": "The selected direction was incomplete. Get the cards again and pick one.",
        "ja": "選んだ方向が不完全だった。カードを取り直して選ぶ。",
    },
    "invalid_post": {
        "ko": "본문이 빈 채로 돌아왔다. 다시 시도한다.",
        "en": "The post came back without a body. Try again.",
        "ja": "本文が空のまま返ってきた。再試行する。",
    },

    # ─── 에디터 ───
    "editor_title": {
        "ko": "완성한 포스트",
        "en": "Finished post",
        "ja": "完成したポスト",
    },
    "editor_hint": {
        "ko": "고치면 발행 큐 초안에 자동으로 저장된다.",
        "en": "Edits autosave into the publish-queue draft.",
        "ja": "編集すると公開キューの下書きに自動保存される。",
    },
    "editor_open_x": {
        "ko": "X 작성 화면 열기",
        "en": "Open the X composer",
        "ja": "Xの作成画面を開く",
    },
    "editor_save": {
        "ko": "발행 큐에 저장",
        "en": "Save to publish queue",
        "ja": "公開キューに保存",
    },
    "editor_mark_published": {
        "ko": "게시했음",
        "en": "I posted it",
        "ja": "投稿した",
    },
    "editor_saved": {
        "ko": "발행 큐에 저장했다.",
        "en": "Saved to the publish queue.",
        "ja": "公開キューに保存した。",
    },
    "editor_published": {
        "ko": "발행 기록에 남겼다.",
        "en": "Recorded as published.",
        "ja": "公開済みとして記録した。",
    },
    "editor_publish_failed": {
        "ko": "이미 발행된 글이라 기록하지 않았다.",
        "en": "Already published, so nothing was recorded.",
        "ja": "すでに公開済みのため記録しなかった。",
    },
    "editor_empty": {
        "ko": "본문이 비어 있다.",
        "en": "The post body is empty.",
        "ja": "本文が空だ。",
    },
    "queue_busy": {
        "ko": "저장 잠금 대기 시간이 지났다. 잠시 뒤 다시 시도한다.",
        "en": "Timed out waiting for the queue lock. It will retry shortly.",
        "ja": "保存ロックの待ち時間を超えた。少し後に再試行する。",
    },

    # ─── 내 글: 하루 한 장면 ───
    "scene_title": {
        "ko": "하루 한 장면",
        "en": "A moment from today",
        "ja": "今日のひとコマ",
    },
    "scene_hint": {
        "ko": "오늘 있었던 일 한두 줄. 사진은 있으면 붙인다.",
        "en": "Write a line or two about today. Add a photo if you like.",
        "ja": "今日の出来事を一、二行。写真も添えられます。",
    },
    "scene_placeholder": {
        "ko": "예: 퇴근길에 본 노을이 배포 로그보다 길었다",
        "en": "Example: The sunset on my way home outlasted the deploy logs",
        "ja": "例：帰り道の夕焼けはデプロイログより長かった",
    },
    "scene_required": {
        "ko": "한 줄이라도 먼저 적는다.",
        "en": "Write at least one line first.",
        "ja": "まず一行書いてください。",
    },
    "scene_too_long": {
        "ko": "280자까지만 받는다.",
        "en": "Keep it to 280 characters.",
        "ja": "280文字まで入力できます。",
    },
    "scene_photo_label": {
        "ko": "사진 붙이기(선택)",
        "en": "Attach a photo (optional)",
        "ja": "写真を添付（任意）",
    },
    "scene_photo_too_big": {
        "ko": "사진은 5MB까지다.",
        "en": "Photos can be up to 5 MB.",
        "ja": "写真は5 MBまでです。",
    },
    "scene_photo_bad_type": {
        "ko": "JPG(.jpg, .jpeg), PNG, GIF, WebP 사진을 선택해 주세요.",
        "en": "Choose a JPG (.jpg, .jpeg), PNG, GIF, or WebP image.",
        "ja": "JPG（.jpg、.jpeg）、PNG、GIF、WebPの写真を選んでください。",
    },
    "scene_photo_save_error": {
        "ko": "사진을 저장하지 못했어요. 다시 시도해 주세요.",
        "en": "Couldn't save the photo. Try again.",
        "ja": "写真を保存できませんでした。もう一度お試しください。",
    },
    "scene_remove_photo": {
        "ko": "첨부 사진 빼기",
        "en": "Remove attached photo",
        "ja": "添付した写真を外す",
    },
    "scene_submit": {
        "ko": "다듬어 보기",
        "en": "Polish my text",
        "ja": "文章を整える",
    },
    "scene_original_label": {
        "ko": "내가 쓴 그대로",
        "en": "My original",
        "ja": "自分で書いた文",
    },
    "scene_polished_label": {
        "ko": "다듬은 글",
        "en": "Polished text",
        "ja": "整えた文",
    },
    "scene_same_notice": {
        "ko": "고칠 데가 없어서 그대로 두었다.",
        "en": "Your text was ready as written.",
        "ja": "直すところがなかったので、そのままにしました。",
    },
    "scene_fallback_notice": {
        "ko": "AI가 없던 내용({detail})을 넣어서 원문 그대로 두었다.",
        "en": "AI added details ({detail}), so we kept your original.",
        "ja": "AIが元の文にない内容（{detail}）を足したため、原文を残しました。",
    },
    "scene_guard_detail": {
        "ko": "검사를 통과하지 못한 수정",
        "en": "edits that failed validation",
        "ja": "確認を通過しなかった修正",
    },
    "scene_pick": {
        "ko": "이걸로 초안",
        "en": "Save this draft",
        "ja": "これを下書きにする",
    },
    "scene_saved": {
        "ko": "초안으로 넣었다. 발행은 승인해야 나간다.",
        "en": "Saved as a draft. Review it before publishing.",
        "ja": "下書きに保存しました。公開前にご確認ください。",
    },
    "scene_media_manual": {
        "ko": "사진이 있는 글은 자동 발행하지 않는다. X 작성 화면에서 사진을 붙여 올리고 '게시했음'을 누른다.",
        "en": "Add the photo in the X composer, publish the post, then select ‘Mark as posted’. Photo posts are published manually.",
        "ja": "Xの投稿画面で写真を添えて投稿し、「投稿済みにする」を押してください。写真付きの投稿は手動で公開します。",
    },

    # ─── 발행: 필터 ───
    "publish_filter_draft": {
        "ko": "초안",
        "en": "Draft",
        "ja": "下書き",
    },
    "publish_filter_scheduled": {
        "ko": "예약",
        "en": "Scheduled",
        "ja": "予約",
    },
    "publish_filter_failed": {
        "ko": "실패",
        "en": "Failed",
        "ja": "失敗",
    },
    "publish_filter_published": {
        "ko": "발행됨",
        "en": "Published",
        "ja": "公開済み",
    },
    "publish_loading": {
        "ko": "불러오는 중이다.",
        "en": "Loading.",
        "ja": "読み込み中。",
    },
    "publish_empty_draft": {
        "ko": "아직 초안이 없다.",
        "en": "No drafts yet.",
        "ja": "まだ下書きがない。",
    },
    "publish_empty_scheduled": {
        "ko": "예약된 글이 없다.",
        "en": "Nothing scheduled.",
        "ja": "予約された投稿がない。",
    },
    "publish_empty_failed": {
        "ko": "검토할 실패·반려 글이 없다.",
        "en": "No failed or rejected posts to review.",
        "ja": "確認が必要な失敗・却下はない。",
    },
    "publish_empty_published": {
        "ko": "아직 발행한 글이 없다.",
        "en": "Nothing published yet.",
        "ja": "まだ公開した投稿がない。",
    },

    # ─── 발행: 카드 행동 ───
    "publish_schedule_cta": {
        "ko": "다음 슬롯에 예약",
        "en": "Schedule into the next slot",
        "ja": "次のスロットに予約",
    },
    "publish_reject_cta": {
        "ko": "반려",
        "en": "Reject",
        "ja": "却下",
    },
    "publish_rejected_notice": {
        "ko": "반려했어요. 실패 탭에서 다시 볼 수 있어요.",
        "en": "Rejected. You can find it under Failed.",
        "ja": "却下しました。失敗タブで確認できます。",
    },
    "publish_undo_reject": {
        "ko": "되돌리기",
        "en": "Undo",
        "ja": "元に戻す",
    },
    "publish_retry_cta": {
        "ko": "다시 예약",
        "en": "Reschedule",
        "ja": "再予約",
    },
    "publish_scheduled_notice": {
        "ko": "다음 슬롯에 예약했다.",
        "en": "Scheduled into the next slot.",
        "ja": "次のスロットに予約した。",
    },
    "publish_view_details": {
        "ko": "자세히 보기",
        "en": "View details",
        "ja": "詳しく見る",
    },
    "publish_hide_details": {
        "ko": "접기",
        "en": "Hide",
        "ja": "閉じる",
    },
    "publish_reuse_cta": {
        "ko": "복제해서 새 초안 만들기",
        "en": "Duplicate into a new draft",
        "ja": "複製して新しい下書きを作る",
    },
    "publish_reuse_done": {
        "ko": "새 초안을 만들었다. 원본은 그대로 남아 있다.",
        "en": "Made a new draft. The original is untouched.",
        "ja": "新しい下書きを作った。元の投稿はそのまま残る。",
    },
    "publish_editor_back": {
        "ko": "목록으로 돌아가기",
        "en": "Back to the list",
        "ja": "リストに戻る",
    },
    "publish_view_on_x": {
        "ko": "X에서 보기",
        "en": "View on X",
        "ja": "Xで見る",
    },

    # ─── 발행: 카드 상태·타임스탬프 ───
    "publish_slot_label": {
        "ko": "발행 예정",
        "en": "Scheduled for",
        "ja": "発行予定",
    },
    "publish_published_at_label": {
        "ko": "발행 시각",
        "en": "Published at",
        "ja": "公開時刻",
    },
    "publish_created_at_label": {
        "ko": "작성",
        "en": "Created",
        "ja": "作成",
    },
    "publish_status_approved": {
        "ko": "승인됨 · 슬롯 대기 중",
        "en": "Approved · waiting for its slot",
        "ja": "承認済み・スロット待ち",
    },
    "publish_status_publishing": {
        "ko": "발행 시도 중 · 지금은 읽기 전용이다",
        "en": "Publishing now · read-only for the moment",
        "ja": "発行処理中・今は読み取り専用",
    },
    "publish_status_error": {
        "ko": "발행 결과를 확인할 수 없다. 다시 예약하기 전에 X에 이미 올라갔는지 본다.",
        "en": "The publish outcome is unknown. Check X before rescheduling.",
        "ja": "発行結果が確認できない。再予約前にXを確認する。",
    },
    "publish_status_rejected": {
        "ko": "반려됨 · 다시 슬롯 큐로 돌아가지 않는다.",
        "en": "Rejected · it will not re-enter the slot queue.",
        "ja": "却下済み・スロットキューには戻らない。",
    },
    "publish_status_manual": {
        "ko": "수동 발행",
        "en": "Manually published",
        "ja": "手動公開",
    },
    "publish_status_api": {
        "ko": "API 발행",
        "en": "Published via API",
        "ja": "API経由で公開",
    },

    # ─── 발행: 콘텐츠 기둥 ───
    "publish_pillar_build_in_public": {
        "ko": "빌드 인 퍼블릭",
        "en": "Build in public",
        "ja": "ビルド・イン・パブリック",
    },
    "publish_pillar_retrospective": {
        "ko": "회고",
        "en": "Retrospective",
        "ja": "振り返り",
    },
    "publish_pillar_tip": {
        "ko": "팁",
        "en": "Tip",
        "ja": "ヒント",
    },
    "publish_pillar_curation": {
        "ko": "큐레이션",
        "en": "Curation",
        "ja": "キュレーション",
    },

    # ─── 설정 ───
    "settings_title": {
        "ko": "설정",
        "en": "Settings",
        "ja": "設定",
    },
    "settings_open": {
        "ko": "설정 열기",
        "en": "Open settings",
        "ja": "設定を開く",
    },
    "settings_language": {
        "ko": "언어",
        "en": "Language",
        "ja": "言語",
    },
    "settings_theme": {
        "ko": "테마",
        "en": "Theme",
        "ja": "テーマ",
    },
    "settings_theme_light": {
        "ko": "밝게",
        "en": "Light",
        "ja": "ライト",
    },
    "settings_theme_dark": {
        "ko": "어둡게",
        "en": "Dark",
        "ja": "ダーク",
    },
    "settings_engine": {
        "ko": "엔진",
        "en": "Engine",
        "ja": "エンジン",
    },
    "settings_engine_hint": {
        "ko": "로컬 CLI 와 데모만 쓴다. 이 워크스페이스는 API 키를 받지 않는다.",
        "en": "Local CLIs and Demo only. This workspace never takes an API key.",
        "ja": "ローカル CLI と Demo のみ。このワークスペースは API キーを受け取らない。",
    },
    "settings_api_notice": {
        "ko": "xAI API 가 필요하면 기존 Streamlit 앱에서 쓴다. 여기서는 키를 입력받지도, 저장하지도 않는다.",
        "en": "Need the xAI API? Use the legacy Streamlit app. Keys are never entered or stored here.",
        "ja": "xAI API が必要なら従来の Streamlit アプリを使う。ここではキーを入力も保存もしない。",
    },
    "settings_save": {
        "ko": "저장",
        "en": "Save",
        "ja": "保存",
    },
    "settings_close": {
        "ko": "닫기",
        "en": "Close",
        "ja": "閉じる",
    },
}


def current_language() -> str:
    """사용자 스토리지에 저장된 언어. 스토리지가 없으면 한국어."""
    return normalize_language(stored_language())


def stored_language() -> str | None:
    """저장된 언어 원본값. UI 컨텍스트 밖에서는 None."""
    try:
        return app.storage.user.get("language")
    except (RuntimeError, KeyError, AssertionError):
        # 요청 컨텍스트 밖(워커/임포트 시점)에서는 스토리지가 없다.
        return None


def copy(key: str, language: str | None = None, **kwargs) -> str:
    """워크스페이스 문구를 돌려준다. 매핑에 없으면 i18n 사전으로 위임한다."""
    lang = current_language() if language is None else normalize_language(language)
    entry = _W.get(key)
    if entry is None:
        return translate(key, lang, **kwargs)
    text = entry.get(lang, entry.get(DEFAULT_LANGUAGE, key))
    # i18n.translate 와 같은 규칙: kwargs 가 있을 때만 format 한다.
    # 문구에 들어 있는 리터럴 중괄호가 KeyError 를 내지 않게 하기 위해서다.
    if kwargs:
        text = text.format(**kwargs)
    return text
