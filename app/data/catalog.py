"""Immutable domain catalogs for Aurelia Grand rooms and fine dining."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import MenuCategory, RoomType


@dataclass(frozen=True, slots=True)
class RoomSpec:
    """Specification and inventory pool for a room category."""

    room_type: RoomType
    name: str
    nightly_rate: int
    capacity: int
    floor_label: str
    tagline: str
    description: str
    room_numbers: tuple[int, ...]
    amenities: tuple[str, ...]
    accent_color: str


@dataclass(frozen=True, slots=True)
class MenuItem:
    """Immutable restaurant dish definition."""

    item_id: int
    name: str
    category: MenuCategory
    price: int
    is_popular: bool = False


ROOM_CATALOG: dict[RoomType, RoomSpec] = {
    RoomType.STANDARD_NON_AC: RoomSpec(
        room_type=RoomType.STANDARD_NON_AC,
        name="Standard Non-AC",
        nightly_rate=3500,
        capacity=2,
        floor_label="3rd Floor · East Wing",
        tagline="Breezy Balcony Comfort",
        description=(
            "Sunlit double room crafted with warm timber accents, a private balcony, "
            "and dedicated seating for serene stays."
        ),
        room_numbers=tuple(range(301, 311)),
        amenities=(
            "1 Double Bed",
            "Private Balcony",
            "Television",
            "Telephone",
            "Double-Door Cupboard",
            "Coffee Table & 2 Sofas",
        ),
        accent_color="#8C6D46",
    ),
    RoomType.STANDARD_AC: RoomSpec(
        room_type=RoomType.STANDARD_AC,
        name="Standard AC",
        nightly_rate=4000,
        capacity=2,
        floor_label="3rd Floor · Courtyard View",
        tagline="Climate-Controlled Elegance",
        description=(
            "Refined double suite featuring quiet split air-conditioning, lounge seating, "
            "and an open balcony overlooking the courtyard."
        ),
        room_numbers=tuple(range(311, 321)),
        amenities=(
            "1 Double Bed",
            "Split / Window AC",
            "Private Balcony",
            "Television",
            "Telephone",
            "Double-Door Cupboard",
            "Coffee Table & 2 Sofas",
        ),
        accent_color="#1D3557",
    ),
    RoomType.THREE_BED_NON_AC: RoomSpec(
        room_type=RoomType.THREE_BED_NON_AC,
        name="3-Bed Non-AC",
        nightly_rate=4500,
        capacity=3,
        floor_label="4th Floor · Garden Terrace",
        tagline="Spacious Family Retreat",
        description=(
            "Generous triple-occupancy suite combining a double bed, single bed, "
            "extended wardrobe, and a terrace balcony with accent chairs."
        ),
        room_numbers=tuple(range(401, 411)),
        amenities=(
            "1 Double + 1 Single Bed",
            "Balcony with Accent Seating",
            "Triple-Door Cupboard",
            "Television",
            "Telephone",
            "Coffee Table & 2 Sofas",
            "Side Table",
        ),
        accent_color="#2A6F68",
    ),
    RoomType.THREE_BED_AC: RoomSpec(
        room_type=RoomType.THREE_BED_AC,
        name="3-Bed AC",
        nightly_rate=5000,
        capacity=3,
        floor_label="4th Floor · Signature Horizon",
        tagline="Flagship Luxury Suite",
        description=(
            "Our flagship air-conditioned family suite offering maximum space, "
            "triple sleeping comfort, and sunset terrace seating."
        ),
        room_numbers=tuple(range(411, 421)),
        amenities=(
            "1 Double + 1 Single Bed",
            "Split / Window AC",
            "Balcony with Accent Seating",
            "Triple-Door Cupboard",
            "Television",
            "Telephone",
            "Coffee Table & 2 Sofas",
            "Side Table",
        ),
        accent_color="#B6862C",
    ),
}

TOTAL_ROOMS: int = sum(len(spec.room_numbers) for spec in ROOM_CATALOG.values())

_MENU_ITEMS: tuple[MenuItem, ...] = (
    # Beverages & Light Bites
    MenuItem(1, "Regular Tea", MenuCategory.BEVERAGES, 20),
    MenuItem(2, "Masala Tea", MenuCategory.BEVERAGES, 25, is_popular=True),
    MenuItem(3, "Coffee", MenuCategory.BEVERAGES, 25),
    MenuItem(4, "Cold Drink", MenuCategory.BEVERAGES, 25),
    MenuItem(5, "Bread Butter", MenuCategory.BEVERAGES, 30),
    MenuItem(6, "Bread Jam", MenuCategory.BEVERAGES, 30),
    MenuItem(7, "Veg. Sandwich", MenuCategory.BEVERAGES, 50),
    MenuItem(8, "Veg. Toast Sandwich", MenuCategory.BEVERAGES, 50),
    MenuItem(9, "Cheese Toast Sandwich", MenuCategory.BEVERAGES, 70),
    MenuItem(10, "Grilled Sandwich", MenuCategory.BEVERAGES, 70, is_popular=True),
    # Soups
    MenuItem(11, "Tomato Soup", MenuCategory.SOUPS, 110),
    MenuItem(12, "Hot & Sour", MenuCategory.SOUPS, 110),
    MenuItem(13, "Veg. Noodle Soup", MenuCategory.SOUPS, 110),
    MenuItem(14, "Sweet Corn", MenuCategory.SOUPS, 110),
    MenuItem(15, "Veg. Manchow", MenuCategory.SOUPS, 110, is_popular=True),
    # Main Course
    MenuItem(16, "Shahi Paneer", MenuCategory.MAIN_COURSE, 110, is_popular=True),
    MenuItem(17, "Kadai Paneer", MenuCategory.MAIN_COURSE, 110),
    MenuItem(18, "Handi Paneer", MenuCategory.MAIN_COURSE, 120),
    MenuItem(19, "Palak Paneer", MenuCategory.MAIN_COURSE, 120),
    MenuItem(20, "Chilli Paneer", MenuCategory.MAIN_COURSE, 140),
    MenuItem(21, "Matar Mushroom", MenuCategory.MAIN_COURSE, 140),
    MenuItem(22, "Mix Veg", MenuCategory.MAIN_COURSE, 140),
    MenuItem(23, "Jeera Aloo", MenuCategory.MAIN_COURSE, 140),
    MenuItem(24, "Malai Kofta", MenuCategory.MAIN_COURSE, 140, is_popular=True),
    MenuItem(25, "Aloo Matar", MenuCategory.MAIN_COURSE, 140),
    MenuItem(26, "Dal Fry", MenuCategory.MAIN_COURSE, 140),
    MenuItem(27, "Dal Makhani", MenuCategory.MAIN_COURSE, 150, is_popular=True),
    MenuItem(28, "Dal Tadka", MenuCategory.MAIN_COURSE, 150),
    # Roti & Breads
    MenuItem(29, "Plain Roti", MenuCategory.ROTI, 15),
    MenuItem(30, "Butter Roti", MenuCategory.ROTI, 15),
    MenuItem(31, "Tandoori Roti", MenuCategory.ROTI, 20),
    MenuItem(32, "Butter Naan", MenuCategory.ROTI, 20, is_popular=True),
    # Rice
    MenuItem(33, "Plain Rice", MenuCategory.RICE, 90),
    MenuItem(34, "Jeera Rice", MenuCategory.RICE, 90),
    MenuItem(35, "Veg Pulao", MenuCategory.RICE, 110, is_popular=True),
    MenuItem(36, "Peas Pulao", MenuCategory.RICE, 110),
    # South Indian
    MenuItem(37, "Plain Dosa", MenuCategory.SOUTH_INDIAN, 100),
    MenuItem(38, "Onion Dosa", MenuCategory.SOUTH_INDIAN, 110),
    MenuItem(39, "Masala Dosa", MenuCategory.SOUTH_INDIAN, 130, is_popular=True),
    MenuItem(40, "Paneer Dosa", MenuCategory.SOUTH_INDIAN, 130),
    MenuItem(41, "Rice Idli", MenuCategory.SOUTH_INDIAN, 130),
    MenuItem(42, "Sambhar Vada", MenuCategory.SOUTH_INDIAN, 140),
    # Ice Cream
    MenuItem(43, "Vanilla", MenuCategory.ICE_CREAM, 60),
    MenuItem(44, "Strawberry", MenuCategory.ICE_CREAM, 60),
    MenuItem(45, "Pineapple", MenuCategory.ICE_CREAM, 60),
    MenuItem(46, "Butter Scotch", MenuCategory.ICE_CREAM, 60, is_popular=True),
)

MENU_CATALOG: dict[int, MenuItem] = {item.item_id: item for item in _MENU_ITEMS}


def get_menu_by_category() -> dict[MenuCategory, list[MenuItem]]:
    """Group restaurant dishes cleanly by culinary category."""
    grouped: dict[MenuCategory, list[MenuItem]] = {cat: [] for cat in MenuCategory}
    for item in _MENU_ITEMS:
        grouped[item.category].append(item)
    return grouped
