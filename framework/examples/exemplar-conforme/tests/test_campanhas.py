from campanhas.controller import get_campanhas


class _Req:
    def __init__(self, tags):
        self.query = {"tags": tags}


def test_get_campanhas_aceita_tags():
    assert get_campanhas(_Req("promo"))["tags"] == "promo"
