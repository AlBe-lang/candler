from candler.collect import signals
from candler.i18n import table


def test_flags_dm_gate_bio_shortener_promo():
    text = ("설치 명령어는 댓글 남겨 주시면 DM으로 보내드립니다\nlink in bio!\nhttps://bit.ly/abc\n전자책은 프로필 링크로\n"
            "Comment SKILL and I'll DM you the link")
    kinds = {f["kind"] for f in signals.flags(text)}
    assert kinds == {"dm_gate", "link_in_bio", "shortener", "promo"}


def test_repos_and_links():
    text = "1위 github.com/zeta-org/zeta-tool\nsee https://github.com/example-org/example-skill.git, and www.example-skill.com/"
    assert signals.repos(text) == ["example-org/example-skill", "zeta-org/zeta-tool"]
    assert "www.example-skill.com/" in signals.links(text)


def test_news_sentence_is_not_promo():
    assert signals.flags("탕비실 다과 역시 제공되지 않아") == []


def test_both_languages_have_the_same_keys():
    assert set(table("en")) == set(table("ko"))
