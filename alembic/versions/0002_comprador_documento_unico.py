from alembic import op

import sqlalchemy as sa

revision = "0002"

down_revision = "0001"

branch_labels = None

depends_on = None

def _nombres(tabla):

    insp = sa.inspect(op.get_bind())

    return ({i["name"] for i in insp.get_indexes(tabla)}
            | {u["name"] for u in insp.get_unique_constraints(tabla)})

def upgrade():

    existentes = _nombres("compradores")

    if "uq_comprador_usuario_documento" in existentes:

        op.drop_constraint("uq_comprador_usuario_documento",
                           "compradores", type_="unique")

    if "uq_comprador_documento" not in existentes:

        op.create_unique_constraint("uq_comprador_documento",
                                    "compradores", ["documento"])

def downgrade():

    raise RuntimeError("Reversión con borrado de datos deshabilitada")
