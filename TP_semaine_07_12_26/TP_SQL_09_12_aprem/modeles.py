"""TP SQLAlchemy  KBO  modèles des tables et connexion à la base.

Chaque classe Python décrit une table de la base : chaque attribut est une colonne
SQLAlchemy se sert de ces classes pour créer les tables (chargement.py)
et pour écrire les requêtes (questions.py)

Relations entre les tables :
  - Enterprise 1 n Establishment
        une entreprise a plusieurs établissements ; c'est une vraie clé étrangère
        (establishment.enterprise_number -> enterprise.enterprise_number).
  - Denomination, Address, Activity, Contact
        chaque ligne concerne une « entité » (colonne entity_number), qui est SOIT
        une entreprise, SOIT un établissement. Une clé étrangère ne pouvant pointer
        que vers une seule table, on n'en déclare pas : la relation est décrite dans
        le modèle Enterprise (primaryjoin) et la colonne entity_number est indexée
        pour que les jointures restent rapides.
  - Code
        dictionnaire des libellés : (catégorie, code, langue) -> description.
        Exemple : ("JuridicalForm", "014", "FR") -> "Société anonyme".
"""

from datetime import date
from pathlib import Path

from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# La base est un fichier SQLite, kbo.db.
DOSSIER = Path(__file__).parent
FICHIER_BASE = DOSSIER / "kbo.db"

#« engine » est le point d'accès à la base : toutes les connexions passent par lui
engine = create_engine(f"sqlite:///{FICHIER_BASE}")


class Base(DeclarativeBase):
    """Classe mère de tous les modèles : elle regroupe la description de toutes les tables."""

# Entreprises et établissements
class Enterprise(Base):
    """Une entreprise (enterprise.csv). Son numéro, ex. 0200.065.765, est la clé primaire."""

    __tablename__ = "enterprise"

    # Mapped[str] = colonne obligatoire ; Mapped[str | None] = colonne qui peut être vide.
    enterprise_number: Mapped[str] = mapped_column(primary_key=True)
    status: Mapped[str | None]               # AC = active
    juridical_situation: Mapped[str | None]  # 000 = situation normale, 050 = faillite...
    type_of_enterprise: Mapped[str | None]   # 1 = personne physique, 2 = personne morale
    juridical_form: Mapped[str | None]       # code de la forme juridique (libellé dans la table code)
    juridical_form_cac: Mapped[str | None]   # forme selon le nouveau Code des sociétés
    start_date: Mapped[date | None]          # date de création

    # Relations, elles permettent d'écrire entreprise.establishments, entreprise.addresses...
    # Les quatre dernières passent par entity_number, sans clé étrangère (voir plus haut) :
    # « foreign() » indique quelle colonne joue le rôle de clé étrangère, et viewonly=True,
    #signifie que la relation sert à lire les données, pas à les modifier.
    establishments: Mapped[list["Establishment"]] = relationship(back_populates="enterprise")
    denominations: Mapped[list["Denomination"]] = relationship(
        primaryjoin="Enterprise.enterprise_number == foreign(Denomination.entity_number)",
        viewonly=True,
    )
    addresses: Mapped[list["Address"]] = relationship(
        primaryjoin="Enterprise.enterprise_number == foreign(Address.entity_number)",
        viewonly=True,
    )
    activities: Mapped[list["Activity"]] = relationship(
        primaryjoin="Enterprise.enterprise_number == foreign(Activity.entity_number)",
        viewonly=True,
    )
    contacts: Mapped[list["Contact"]] = relationship(
        primaryjoin="Enterprise.enterprise_number == foreign(Contact.entity_number)",
        viewonly=True,
    )


class Establishment(Base):
    """Un établissement (establishment.csv) : un lieu d'activité rattaché à une entreprise."""

    __tablename__ = "establishment"

    establishment_number: Mapped[str] = mapped_column(primary_key=True)  
    start_date: Mapped[date | None]
    # Clé étrangère vers l'entreprise ; index=True accélère le comptage par entreprise (question 3).
    enterprise_number: Mapped[str] = mapped_column(
        ForeignKey("enterprise.enterprise_number"), index=True
    )

    enterprise: Mapped[Enterprise] = relationship(back_populates="establishments")



# Tables rattachées à une entité (entreprise OU établissement)
# Elles n'ont pas d'identifiant dans le CSV : on ajoute une clé primaire « id »
# numérotée automatiquement. entity_number est indexé pour les jointures.


class Denomination(Base):
    """Un nom (denomination.csv). Une entité peut avoir plusieurs noms et plusieurs langues."""

    __tablename__ = "denomination"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_number: Mapped[str] = mapped_column(index=True)
    language: Mapped[str | None]              # 1 = français, 2 = néerlandais, 0 = inconnue...
    type_of_denomination: Mapped[str | None]  # 001 = officielle, 002 = abréviation, 003 = commerciale
    denomination: Mapped[str | None]


class Address(Base):
    """Une adresse (address.csv) : siège (REGO) d'une entreprise ou adresse d'un établissement (BAET)."""

    __tablename__ = "address"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_number: Mapped[str] = mapped_column(index=True)
    type_of_address: Mapped[str | None]  # REGO = siège, BAET = établissement, ABBR = succursale
    country_nl: Mapped[str | None]       # pays (vide pour la Belgique)
    country_fr: Mapped[str | None]
    zipcode: Mapped[str | None]
    municipality_nl: Mapped[str | None]  # commune en néerlandais (ex. Brussel)
    municipality_fr: Mapped[str | None]  # commune en français (ex. Bruxelles)
    street_nl: Mapped[str | None]
    street_fr: Mapped[str | None]
    house_number: Mapped[str | None]
    box: Mapped[str | None]
    extra_address_info: Mapped[str | None]
    date_striking_off: Mapped[date | None]  # date de radiation de l'adresse


class Activity(Base):
    """Une activité (activity.csv) : un code NACE, dans une version donnée (2003, 2008, 2025)."""

    __tablename__ = "activity"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_number: Mapped[str] = mapped_column(index=True)
    activity_group: Mapped[str | None]   # 001 = activités TVA, 006 = activités ONSS...
    nace_version: Mapped[str | None]     # 2003, 2008 ou 2025
    nace_code: Mapped[str | None]        # pas d'index ici : il est créé à la question 6
    classification: Mapped[str | None]   # MAIN = principale, SECO = secondaire, ANCI = auxiliaire


class Contact(Base):
    """Un moyen de contact (contact.csv) : téléphone, e-mail, site web, fax."""

    __tablename__ = "contact"

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_number: Mapped[str] = mapped_column(index=True)
    entity_contact: Mapped[str | None]  # ENT = entreprise, EST = établissement
    contact_type: Mapped[str | None]    # TEL, EMAIL, WEB, FAX
    value: Mapped[str | None]


class Code(Base):
    """Dictionnaire des libellés (code.csv). La clé primaire combine catégorie, code et langue."""

    __tablename__ = "code"

    category: Mapped[str] = mapped_column(primary_key=True)  # ex. JuridicalForm, Nace2025
    code: Mapped[str] = mapped_column(primary_key=True)      # ex. 014, 56111
    language: Mapped[str] = mapped_column(primary_key=True)  # FR ou NL
    description: Mapped[str | None]                          # ex. Société anonyme