"""TP SQLAlchemy KBO réponses aux 6 questions, uniquement avec l'ORM.

Chaque question est une fonction qui construit une requête avec select()
puis l'exécute avec la session. Aucune requête SQL n'est écrite à la main,
sauf l'instruction EXPLAIN QUERY PLAN de la question 6.

python chargement.py pour créer et remplir kbo.db puis lancer questions.py 
"""

from datetime import date

from sqlalchemy import Index, and_, exists, func, select
from sqlalchemy.orm import Session

from modeles import (
    FICHIER_BASE, Activity, Address, Code, Contact, Denomination, Enterprise,
    Establishment, engine,
)

# Valeurs codées utilisées dans les requêtes (vérifiées avec exploration.py et code.csv).
LANGUE_FR = "1"                    # denomination.language : 1 = français, 2 = néerlandais, 0 = inconnue
DENOMINATION_OFFICIELLE = "001"    # denomination.type_of_denomination : 001 = dénomination officielle
DATE_INCONNUE = date(1800, 1, 1)   # date de remplissage utilisée quand la vraie date de création est inconnue

# Index de la question 6. Il n'est pas déclaré dans modeles.py, pour que la table activity
# soit créée sans lui, on peut ainsi comparer le plan d'exécution avant et après.
INDEX_NACE = Index("ix_activity_nace_code", Activity.nace_code)


def nom_officiel(numero_entreprise):
    """Sous-requête qui renvoie LE nom officiel d'une entreprise (en français s'il existe).

    Une entreprise peut avoir plusieurs dénominations officielles (une par langue).
    On les trie pour mettre le français en premier, puis on n'en garde qu'une (limit 1).
    scalar_subquery() permet de l'utiliser comme une colonne dans un autre select().
    """
    return (
        select(Denomination.denomination)
        .where(
            Denomination.entity_number == numero_entreprise,
            Denomination.type_of_denomination == DENOMINATION_OFFICIELLE,
        )
        # (language != "1") vaut 0 pour le français et 1 pour les autres langues :
        # le tri croissant place donc le français en tête.
        .order_by(Denomination.language != LANGUE_FR)
        .limit(1)
        .scalar_subquery()
    )


# Questions
def q1_sieges_a_bruxelles(session):
    """1. Entreprises dont le siège social (adresse REGO) est à Bruxelles,
    avec leur dénomination officielle en français."""
    requete = (
        select(Enterprise.enterprise_number, Denomination.denomination)
        # Jointure avec les adresses de l'entreprise (entity_number = numéro d'entreprise).
        .join(Address, Address.entity_number == Enterprise.enterprise_number)
        # Jointure EXTERNE (outerjoin) avec le nom officiel français : une entreprise
        # sans nom en français est quand même gardée, avec un nom vide.
        .outerjoin(
            Denomination,
            and_(
                Denomination.entity_number == Enterprise.enterprise_number,
                Denomination.type_of_denomination == DENOMINATION_OFFICIELLE,
                Denomination.language == LANGUE_FR,
            ),
        )
        # REGO = adresse du siège ; on filtre sur le nom français de la commune.
        .where(Address.type_of_address == "REGO", Address.municipality_fr == "Bruxelles")
        .order_by(Denomination.denomination.nulls_last())   # celles sans nom français à la fin
    )
    return session.execute(requete).all()


def q2_centenaires_sans_telephone(session):
    """2. Entreprises actives, créées il y a plus de 100 ans, sans aucun numéro de téléphone."""
    # Date limite : aujourd'hui moins 100 ans.
    aujourd_hui = date.today()
    try:
        il_y_a_100_ans = aujourd_hui.replace(year=aujourd_hui.year - 100)
    except ValueError:  # le 29 février n'existe pas toutes les années
        il_y_a_100_ans = aujourd_hui.replace(year=aujourd_hui.year - 100, day=28)

    # Condition « l'entreprise a au moins un téléphone » : EXISTS sur la table contact
    # Elle est « corrélée » : elle compare chaque contact à l'entreprise en cours d'examen
    a_un_telephone = exists().where(
        Contact.entity_number == Enterprise.enterprise_number,
        Contact.contact_type == "TEL",
    )
    requete = (
        select(Enterprise.enterprise_number, Enterprise.start_date,
               nom_officiel(Enterprise.enterprise_number))
        .where(
            Enterprise.status == "AC",                 # active
            Enterprise.start_date < il_y_a_100_ans,    # créée il y a plus de 100 ans
            Enterprise.start_date != DATE_INCONNUE,    # on écarte la date de remplissage 01-01-1800
            ~a_un_telephone,                           # ~ = NOT : aucun téléphone
        )
        .order_by(Enterprise.start_date)
    )
    return session.execute(requete).all()


def q3_plus_d_etablissements(session):
    """3. Les 10 entreprises qui ont le plus d'établissements."""
    nb = func.count(Establishment.establishment_number)  
    requete = (
        select(Establishment.enterprise_number, nom_officiel(Establishment.enterprise_number), nb)
        .group_by(Establishment.enterprise_number)   # un groupe (et un comptage) par entreprise
        .order_by(nb.desc())                          # du plus grand nombre au plus petit
        .limit(10)
    )
    return session.execute(requete).all()


def q4_actives_par_forme_juridique(session):
    """4. Nombre d'entreprises actives par forme juridique (libellé en français)."""
    nb = func.count(Enterprise.enterprise_number)
    requete = (
        select(Code.description, nb)
        # La forme juridique est un code (ex. 014), on va chercher son libellé
        # dans la table code, catégorie JuridicalForm, en français.
        .join(
            Code,
            and_(
                Code.category == "JuridicalForm",
                Code.code == Enterprise.juridical_form,
                Code.language == "FR",
            ),
        )
        .where(Enterprise.status == "AC")
        .group_by(Code.description)
        .order_by(nb.desc())
    )
    # Les personnes physiques n'ont pas de forme juridique, la jointure les écarte.
    return session.execute(requete).all()


def code_restauration_service_complet(session):
    """Retrouve dans la table code le code NACE 2025 de « Restauration à service complet »."""
    requete = select(Code.code).where(
        Code.category.like("Nace%2025"),   # catégorie Nace2025
        Code.language == "FR",
        Code.description == "Restauration à service complet",
        func.length(Code.code) == 5,   # codes d'activité à 5 chiffres (les codes à 7 chiffres sont des sous-rubriques)
    )
    return session.scalars(requete).first()


def requete_restaurants(code_nace):
    """Requête de la question 5. Elle est construite à part pour être réutilisée
    telle quelle à la question 6 (plan d'exécution)."""
    return (
        select(Enterprise.enterprise_number, nom_officiel(Enterprise.enterprise_number))
        .join(Activity, Activity.entity_number == Enterprise.enterprise_number)
        .where(
            Activity.classification == "MAIN",   # activité principale
            Activity.nace_version == "2025",     # nomenclature NACE 2025
            Activity.nace_code == code_nace,
        )
        # Une entreprise peut déclarer la même activité plusieurs fois (TVA, ONSS...) :
        # distinct() évite qu'elle apparaisse en double.
        .distinct()
    )


def q5_restaurants(session):
    """5. Entreprises dont l'activité principale (NACE 2025) est « Restauration à service complet »."""
    code_nace = code_restauration_service_complet(session)   # 1re étape : trouver le code
    return code_nace, session.execute(requete_restaurants(code_nace)).all()


def q6_plan_avec_et_sans_index(session):
    """6. Plan d'exécution de la requête 5, sans puis avec un index sur activity.nace_code.

    EXPLAIN QUERY PLAN est une instruction propre à SQLite, absente de l'ORM.
    On compile donc la requête ORM de la question 5 en texte SQL, et on la fait
    précéder de EXPLAIN QUERY PLAN : c'est la seule ligne de SQL du programme.
    L'index lui-même est créé et supprimé avec l'ORM (Index.create / Index.drop).
    """
    code_nace = code_restauration_service_complet(session)
    # literal_binds : les valeurs ("MAIN", "2025", "56111") sont écrites dans le SQL.
    sql = str(requete_restaurants(code_nace).compile(
        engine, compile_kwargs={"literal_binds": True}
    ))
    connexion = session.connection()

    # Avant : on s'assure que l'index n'existe pas, puis on demande le plan.
    INDEX_NACE.drop(connexion, checkfirst=True)
    plan_avant = connexion.exec_driver_sql("EXPLAIN QUERY PLAN " + sql).all()

    # Après : on crée l'index, puis on redemande le plan.
    INDEX_NACE.create(connexion, checkfirst=True)
    plan_apres = connexion.exec_driver_sql("EXPLAIN QUERY PLAN " + sql).all()

    session.commit()
    # Chaque ligne du plan est (id, parent, inutilisé, détail) : on garde le détail.
    return [ligne[-1] for ligne in plan_avant], [ligne[-1] for ligne in plan_apres]



# Affichage
def titre(texte):
    print(f"\n {texte} ")


def afficher(lignes, limite=20):
    """Affiche les `limite` premières lignes, puis le nombre total de lignes."""
    for ligne in lignes[:limite]:
        print("  " + " | ".join("-" if v is None else str(v) for v in ligne))
    if not lignes:
        print("  (aucun résultat)")
    elif len(lignes) > limite:
        print(f"  ... ({len(lignes)} lignes au total)")
    else:
        print(f"  ({len(lignes)} lignes)")


def main():
    if not FICHIER_BASE.exists():
        print("La base n'existe pas : lancez d'abord  python chargement.py")
        return

    # La session ouvre une connexion à la base pour toute la durée du bloc « with ».
    with Session(engine) as session:
        titre("1. Sièges sociaux à Bruxelles (numéro | dénomination officielle FR)")
        afficher(q1_sieges_a_bruxelles(session))

        titre("2. Entreprises actives de plus de 100 ans sans téléphone (numéro | création | nom)")
        afficher(q2_centenaires_sans_telephone(session))

        titre("3. Les 10 entreprises avec le plus d'établissements (numéro | nom | nombre)")
        afficher(q3_plus_d_etablissements(session))

        titre("4. Entreprises actives par forme juridique")
        afficher(q4_actives_par_forme_juridique(session), limite=200)

        titre("5. Restauration à service complet (activité principale, NACE 2025)")
        code_nace, restaurants = q5_restaurants(session)
        print(f"  Code NACE trouvé dans la table code : {code_nace}")
        afficher(restaurants)

        titre("6. Plan d'exécution de la requête 5")
        avant, apres = q6_plan_avec_et_sans_index(session)
        print("  Sans index sur activity.nace_code :")
        for etape in avant:
            print(f"    {etape}")
        print("  Avec index sur activity.nace_code :")
        for etape in apres:
            print(f"    {etape}")


if __name__ == "__main__":
    main()