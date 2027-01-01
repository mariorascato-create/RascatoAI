"""Rakuten TV: i film gratis con la pubblicità. Si vedono nella sua app o nel suo sito."""
APP = ('tv.wuaki.apptv', 'tv.wuaki', '*wuaki*')


def per_tv(codice):
    """L'indirizzo che la app per TV apre sulla scheda del film; con quello del sito si ferma alla pagina iniziale."""
    return 'tv.wuaki.apptv://rakuten.tv/movies/' + codice


def pagina(codice):
    return 'https://www.rakuten.tv/it/movies/' + codice
