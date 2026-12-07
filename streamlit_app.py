from __future__ import annotations

import base64
import io
import wave
from pathlib import Path

import numpy as np
import streamlit as st
import streamlit.components.v1 as components


TITLE = "🪈 나만의 汰·潢·無 음악 스튜디오"
NOTES = ("汰 (청태)", "潢 (청황)", "無 (무)")
NOTE_FREQUENCIES = {"汰 (청태)": 1174, "潢 (청황)": 880, "無 (무)": 784}
NOTE_FILE_NAMES = {"汰 (청태)": "tae", "潢 (청황)": "hwang", "無 (무)": "mu"}
SCORE_KEY = "score"
NAME_KEY = "student_name"
TITLE_KEY = "song_title"
SAMPLE_RATE = 44100
CELL_SECONDS = 1.0
REST_NOTE = "△ (쉼표)"
FIXED_REST_COLUMN = 1
FIXED_REST_BEAT = 5

BASIC_SCORE = (
    ("汰 (청태)", "潢 (청황)", "無 (무)", "潢 (청황)", "汰 (청태)", "無 (무)"),
    ("無 (무)", "潢 (청황)", "汰 (청태)", "潢 (청황)", "無 (무)", REST_NOTE),
)
EMPTY_SCORE = (("",) * 6, ("",) * 5 + (REST_NOTE,))

score_editor = components.declare_component(
    "danso_score_editor",
    path=str(Path(__file__).parent / "components" / "danso_score"),
)


def _set_score(score: tuple[tuple[str, ...], ...]) -> None:
    normalized = [list(notes) for notes in score]
    normalized[FIXED_REST_COLUMN][FIXED_REST_BEAT] = REST_NOTE
    st.session_state[SCORE_KEY] = normalized


def _normalize_score(value: object) -> list[list[str]]:
    allowed_notes = (*NOTES, REST_NOTE)
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(not isinstance(column, list) or len(column) != 6 for column in value)
        or any(note != "" and note not in allowed_notes for column in value for note in column)
    ):
        return [list(column) for column in EMPTY_SCORE]

    normalized = [
        ["" if note == REST_NOTE else note for note in column]
        for column in value
    ]
    normalized[FIXED_REST_COLUMN][FIXED_REST_BEAT] = REST_NOTE
    return normalized


def _validated_score(value: object) -> list[list[str]] | None:
    if not isinstance(value, list) or len(value) != 2:
        return None
    if any(not isinstance(column, list) or len(column) != 6 for column in value):
        return None
    if any(
        note != "" and note not in (*NOTES, REST_NOTE)
        for column in value
        for note in column
    ):
        return None
    if value[FIXED_REST_COLUMN][FIXED_REST_BEAT] != REST_NOTE:
        return None
    if any(
        note == REST_NOTE
        for column_index, column in enumerate(value)
        for beat_index, note in enumerate(column)
        if (column_index, beat_index) != (FIXED_REST_COLUMN, FIXED_REST_BEAT)
    ):
        return None
    return [column.copy() for column in value]


def _synthesized_wav(frequency: int, duration: float) -> bytes:
    sample_count = int(SAMPLE_RATE * duration)
    times = np.arange(sample_count, dtype=np.float64) / SAMPLE_RATE
    envelope = np.ones(sample_count, dtype=np.float64)
    fade_samples = min(int(SAMPLE_RATE * 0.02), sample_count // 2)
    if fade_samples:
        fade = np.linspace(0.0, 1.0, fade_samples, endpoint=False)
        envelope[:fade_samples] = fade
        envelope[-fade_samples:] = fade[::-1]
    samples = (np.sin(2 * np.pi * frequency * times) * envelope * 0.28 * 32767)
    pcm = samples.astype(np.int16)

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm.tobytes())
    return buffer.getvalue()


def _wav_for_note(note: str, duration: float) -> bytes:
    file_stem = NOTE_FILE_NAMES[note]
    candidates = (
        Path(__file__).parent / "audio" / f"{file_stem}.wav",
        Path(__file__).parent / f"{file_stem}.wav",
    )
    for wav_path in candidates:
        if wav_path.is_file():
            with wave.open(str(wav_path), "rb") as wav_file:
                params = wav_file.getparams()
                frames = wav_file.readframes(params.nframes)
            if params.comptype != "NONE":
                raise ValueError(f"{wav_path} 파일은 압축 WAV입니다. 비압축 PCM WAV를 사용해 주세요.")

            target_frames = int(params.framerate * duration)
            frame_size = params.nchannels * params.sampwidth
            frames = frames[: target_frames * frame_size]
            if len(frames) < target_frames * frame_size:
                silence_byte = b"\x80" if params.sampwidth == 1 else b"\x00"
                frames += silence_byte * (target_frames * frame_size - len(frames))

            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as output:
                output.setparams(params._replace(nframes=target_frames))
                output.writeframes(frames)
            return buffer.getvalue()

    return _synthesized_wav(NOTE_FREQUENCIES[note], duration)


@st.cache_data(show_spinner=False)
def _audio_samples(duration: float) -> dict[str, str]:
    return {
        note: base64.b64encode(_wav_for_note(note, duration)).decode("ascii")
        for note in NOTE_FREQUENCIES
    }


def _show_styles(target=st) -> None:
    target.markdown(
        """
        <style>
        .stApp {
            background-image:
                linear-gradient(rgba(255, 255, 255, 0.85), rgba(255, 255, 255, 0.85)),
                url("https://images.unsplash.com/photo-1503095396549-807759245b35?auto=format&fit=crop&w=2400&q=85");
            background-position: center;
            background-size: cover;
            background-attachment: fixed;
        }
        h1, h2, h3 { color: #613c4b; }
        [data-testid="stTextInput"] input {
            background: #FFFFFF;
            color: #222222;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title=TITLE, page_icon="🪈", layout="wide")
    _show_styles()
    st.title(TITLE)

    if SCORE_KEY not in st.session_state:
        _set_score(EMPTY_SCORE)
    else:
        st.session_state[SCORE_KEY] = _normalize_score(st.session_state[SCORE_KEY])
    st.session_state.setdefault("score_editor_version", 0)
    st.session_state.setdefault(NAME_KEY, "")
    st.session_state.setdefault(TITLE_KEY, "")

    info_columns = st.columns(2)
    with info_columns[0]:
        st.text_input("학생 이름", placeholder="이름 입력", key=NAME_KEY)
    with info_columns[1]:
        st.text_input("곡 제목", placeholder="곡 제목 입력", key=TITLE_KEY)

    control_columns = st.columns((1, 1, 2))
    with control_columns[0]:
        load_clicked = st.button("💡 기본 연습곡 불러오기", use_container_width=True)
    with control_columns[1]:
        reset_clicked = st.button("🔄 초기화", use_container_width=True)

    if load_clicked:
        _set_score(BASIC_SCORE)
        st.session_state["score_editor_version"] += 1
    elif reset_clicked:
        _set_score(EMPTY_SCORE)
        st.session_state["score_editor_version"] += 1

    editor_value = score_editor(
        score=st.session_state[SCORE_KEY],
        audio_samples=_audio_samples(CELL_SECONDS),
        cell_seconds=CELL_SECONDS,
        student_name=st.session_state[NAME_KEY],
        song_title=st.session_state[TITLE_KEY],
        key=f"danso-score-editor-{st.session_state['score_editor_version']}",
        default=st.session_state[SCORE_KEY],
    )

    updated_score = _validated_score(editor_value)
    if updated_score is not None and updated_score != st.session_state[SCORE_KEY]:
        st.session_state[SCORE_KEY] = updated_score
        st.rerun()


if __name__ == "__main__":
    main()
