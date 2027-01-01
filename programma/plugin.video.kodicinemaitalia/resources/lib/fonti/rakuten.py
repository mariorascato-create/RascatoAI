"""Rakuten TV: i film gratis con la pubblicità. Si vedono nella sua app o nel suo sito."""
APP = ('tv.wuaki.apptv', 'tv.wuaki', '*wuaki*')


def pagina(codice):
    return 'https://www.rakuten.tv/it/movies/' + codice
