

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from modeles import (
    FICHIER_BASE, Album, Artist, Genre, InvoiceLine, Playlist, PlaylistTrack,
    Track, engine,
)


# Réponse aux 12 questions
MS_PAR_MINUTE = 60000
REVENU = InvoiceLine.unit_price * InvoiceLine.quantity


def q1_artistes_alphabetique(session):
    """1. Tous les artistes, par ordre alphabétique."""
    return session.scalars(select(Artist.name).order_by(Artist.name)).all()


def q2_artistes_commencant_par_a(session):
    """2. Les artistes dont le nom commence par « A »."""
    requete = select(Artist.name).where(Artist.name.startswith("A")).order_by(Artist.name)
    return session.scalars(requete).all()


def q3_morceaux_les_plus_longs(session):
    """3. Les 10 morceaux les plus longs, avec leur durée en minutes."""
    requete = (
        select(Track.name, Track.milliseconds / MS_PAR_MINUTE)
        .order_by(Track.milliseconds.desc())
        .limit(10)
    )
    return session.execute(requete).all()


def q4_morceaux_par_genre(session):
    """4. Nombre de morceaux par genre, du plus fourni au moins fourni."""
    nb = func.count(Track.track_id)
    requete = (
        select(Genre.name, nb)
        .join(Track, Track.genre_id == Genre.genre_id)
        .group_by(Genre.genre_id, Genre.name)
        .order_by(nb.desc())
    )
    return session.execute(requete).all()


def q5_duree_moyenne(session):
    """5. Durée moyenne d'un morceau, en minutes."""
    return session.scalar(select(func.avg(Track.milliseconds) / MS_PAR_MINUTE))


def q6_albums_de_queen(session):
    """6. Tous les albums de l'artiste « Queen »."""
    requete = (
        select(Album.title)
        .join(Artist, Album.artist_id == Artist.artist_id)
        .where(Artist.name == "Queen")
        .order_by(Album.title)
    )
    return session.scalars(requete).all()


def q7_artistes_avec_le_plus_d_albums(session):
    """7. Les 10 artistes qui ont le plus d'albums, avec ce nombre."""
    nb = func.count(Album.album_id)
    requete = (
        select(Artist.name, nb)
        .join(Album, Album.artist_id == Artist.artist_id)
        .group_by(Artist.artist_id, Artist.name)
        .order_by(nb.desc())
        .limit(10)
    )
    return session.execute(requete).all()


def q8_albums_les_plus_longs(session):
    """8. Les 5 albums dont la somme des durées des morceaux est la plus grande."""
    duree = func.sum(Track.milliseconds)
    requete = (
        select(Album.title, duree / MS_PAR_MINUTE)
        .join(Track, Track.album_id == Album.album_id)
        .group_by(Album.album_id, Album.title)
        .order_by(duree.desc())
        .limit(5)
    )
    return session.execute(requete).all()


def q9_nombre_morceaux_iron_maiden(session):
    """9. Nombre total de morceaux de « Iron Maiden », tous albums confondus."""
    requete = (
        select(func.count(Track.track_id))
        .join(Album, Track.album_id == Album.album_id)
        .join(Artist, Album.artist_id == Artist.artist_id)
        .where(Artist.name == "Iron Maiden")
    )
    return session.scalar(requete)


def q10_morceaux_playlist_brazilian_music(session):
    """10. Les morceaux de la playlist « Brazilian Music »."""
    requete = (
        select(Track.name)
        .join(PlaylistTrack, PlaylistTrack.track_id == Track.track_id)
        .join(Playlist, Playlist.playlist_id == PlaylistTrack.playlist_id)
        .where(Playlist.name == "Brazilian Music")
        .order_by(Track.name)
    )
    return session.scalars(requete).all()


def q11_genres_qui_rapportent_le_plus(session):
    """11. Les 5 genres qui rapportent le plus (prix unitaire × quantité)."""
    revenu = func.sum(REVENU)
    requete = (
        select(Genre.name, revenu)
        .join(Track, Track.genre_id == Genre.genre_id)
        .join(InvoiceLine, InvoiceLine.track_id == Track.track_id)
        .group_by(Genre.genre_id, Genre.name)
        .order_by(revenu.desc())
        .limit(5)
    )
    return session.execute(requete).all()


def q12_artistes_qui_rapportent_le_plus(session):
    """12. Les 5 artistes qui rapportent le plus."""
    revenu = func.sum(REVENU)
    requete = (
        select(Artist.name, revenu)
        .join(Album, Album.artist_id == Artist.artist_id)
        .join(Track, Track.album_id == Album.album_id)
        .join(InvoiceLine, InvoiceLine.track_id == Track.track_id)
        .group_by(Artist.artist_id, Artist.name)
        .order_by(revenu.desc())
        .limit(5)
    )
    return session.execute(requete).all()



# Affichage

def titre(texte_titre):
    print(f"\n {texte_titre} ")


def afficher_liste(valeurs):
    for v in valeurs:
        print(f"  {v}")
    if not valeurs:
        print("  (aucun résultat)")


def afficher_paires(lignes, format_valeur="{}"):
    for nom, valeur in lignes:
        print(f"  {nom} : {format_valeur.format(valeur)}")
    if not lignes:
        print("  (aucun résultat)")


def main():
    if not FICHIER_BASE.exists():
        print("La base n'existe pas : lancez d'abord  python chargement.py")
        return
    with Session(engine) as session:
        titre("1. Artistes par ordre alphabétique")
        afficher_liste(q1_artistes_alphabetique(session))

        titre("2. Artistes commençant par A")
        afficher_liste(q2_artistes_commencant_par_a(session))

        titre("3. Les 10 morceaux les plus longs (minutes)")
        afficher_paires(q3_morceaux_les_plus_longs(session), "{:.2f} min")

        titre("4. Nombre de morceaux par genre")
        afficher_paires(q4_morceaux_par_genre(session))

        titre("5. Durée moyenne d'un morceau")
        print(f"  {q5_duree_moyenne(session):.2f} min")

        titre("6. Albums de Queen")
        afficher_liste(q6_albums_de_queen(session))

        titre("7. Les 10 artistes avec le plus d'albums")
        afficher_paires(q7_artistes_avec_le_plus_d_albums(session))

        titre("8. Les 5 albums les plus longs (minutes)")
        afficher_paires(q8_albums_les_plus_longs(session), "{:.2f} min")

        titre("9. Nombre de morceaux d'Iron Maiden")
        print(f"  {q9_nombre_morceaux_iron_maiden(session)}")

        titre("10. Morceaux de la playlist Brazilian Music")
        afficher_liste(q10_morceaux_playlist_brazilian_music(session))

        titre("11. Les 5 genres qui rapportent le plus")
        afficher_paires(q11_genres_qui_rapportent_le_plus(session), "{:.2f} $")

        titre("12. Les 5 artistes qui rapportent le plus")
        afficher_paires(q12_artistes_qui_rapportent_le_plus(session), "{:.2f} $")


if __name__ == "__main__":
    main()
