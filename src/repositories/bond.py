# TODO Добавление динамических фильтров к запросу по образцу
from abc import ABC, abstractmethod

from sqlalchemy import select

from database.base import session_factory
from models.bond import MoexBonds
from schemas.bond import ColumnGroupModel


class AbstractRepository(ABC):
    @abstractmethod
    async def insert_data():
        raise NotImplementedError

    @abstractmethod
    async def update_data():
        raise NotImplementedError

    @abstractmethod
    async def select_bonds():
        raise NotImplementedError


class MoexORM(AbstractRepository):
    """Класс работы с таблицей bonds"""

    @staticmethod
    async def insert_data(bonds: list):
        async with session_factory() as session:
            moex_bond = [MoexBonds(**i) for i in bonds]
            session.add_all(moex_bond)
            await session.commit()

    @staticmethod
    async def update_data(bonds: list):
        fields_to_update = [
            "list_level",
            "days_to_redemption",
            "face_value",
            "coupon_date",
            "coupon_percent",
            "coupon_value",
            "sum_coupon",
            "sum_coupon_percent",
            "highrisk",
            "price",
            "accint",
            "accint_percent",
            "moex_yield",
            "year_percent",
        ]

        async with session_factory() as session:
            secids = [bond["secid"] for bond in bonds]
            # Один запрос вместо N (устранение N+1): загружаем все существующие записи
            result = await session.execute(
                select(MoexBonds).where(MoexBonds.secid.in_(secids))
            )
            existing_by_secid = {record.secid: record for record in result.scalars()}

            for bond_data in bonds:
                existing_record = existing_by_secid.get(bond_data["secid"])

                if existing_record:
                    # Если запись найдена, обновляем ее
                    for field in fields_to_update:
                        setattr(existing_record, field, bond_data[field])
                else:
                    # Если запись не найдена, создаем новую запись
                    session.add(MoexBonds(**bond_data))

            await session.commit()

    @staticmethod
    async def select_bonds(
        fields: list,
        year_percent: tuple,
        list_level: tuple,
        amortizations: bool,
        floater: bool,
        days_to_redemption: tuple,
        ofz_bonds: bool,
        face_unit: str | None,
        limit: int,
    ):
        async with session_factory() as session:
            columns = [getattr(MoexBonds, column_name) for column_name in fields]

            query_filter = [
                MoexBonds.year_percent.between(*year_percent),
                MoexBonds.list_level.between(*list_level),
                MoexBonds.highrisk.is_(False),
                MoexBonds.amortizations.is_(amortizations),
                MoexBonds.floater.is_(floater),
                MoexBonds.sum_coupon > 10,
                MoexBonds.days_to_redemption.between(*days_to_redemption),
            ]

            if ofz_bonds:
                query_filter.append(MoexBonds.type == "ofz_bond")

            if face_unit and face_unit != "all":
                query_filter.append(MoexBonds.face_unit == face_unit)

            query = (
                select(*columns)
                .filter(*query_filter)
                .order_by(MoexBonds.year_percent.desc())
                .limit(limit)
            )
            rows = (await session.execute(query)).all()

        result = ColumnGroupModel(columns=fields, data=[list(i) for i in rows])

        return result
