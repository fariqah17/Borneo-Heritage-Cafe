"""Original illustrative Samarahan Hawker Hub stall and menu data.

These are fictional teaching stalls, not a directory of real businesses.
HALAL is a *demo menu grouping*, not a claim of halal certification.
All prices are editable examples in MYR, not live quotations.
"""

STALLS = [
 ("Sarawak Laksa Lane", "Halal", "Sarawak favourites", ["Classic Chicken Laksa", "Prawn Laksa", "Laksa Special", "Laksa with Egg", "Laksa Vermicelli", "Laksa Mee", "Laksa Combo", "Mini Laksa", "Laksa Extra Prawn", "Laksa Extra Chicken", "Laksa Soup Bowl", "Laksa Family Bowl"]),
 ("Nasi Campur Kampung", "Halal", "Rice & local dishes", ["Nasi Ayam Berempah", "Nasi Kari Ayam", "Nasi Ikan Bakar", "Nasi Daging Masak Hitam", "Nasi Telur Sambal", "Nasi Kerabu", "Nasi Lemak Ayam", "Nasi Kukus", "Nasi Rendang", "Nasi Sambal Sotong", "Nasi Kunyit", "Nasi Campur Set"]),
 ("Satay Ria", "Halal", "Skewers & grill", ["Chicken Satay 6pc", "Beef Satay 6pc", "Mixed Satay 10pc", "Satay Rice Set", "Grilled Chicken Set", "Grilled Fish Set", "BBQ Chicken Wings", "Honey Chicken Skewers", "Satay Wrap", "Satay Noodle Bowl", "Satay Combo A", "Satay Combo B"]),
 ("Ayam Penyet Samarahan", "Halal", "Indonesian favourites", ["Classic Ayam Penyet", "Ayam Geprek", "Ayam Bakar", "Ikan Penyet", "Tempe Penyet", "Ayam Crispy Rice", "Sambal Chicken Bowl", "Nasi Ayam Sambal", "Ayam Penyet Extra Rice", "Sup Ayam", "Penyet Set A", "Penyet Set B"]),
 ("Roti & Murtabak", "Halal", "Indian Muslim breads", ["Roti Canai", "Roti Telur", "Roti Cheese", "Roti Tissue", "Roti Planta", "Roti Bawang", "Roti Sardin", "Murtabak Ayam", "Murtabak Daging", "Chapati Dal", "Naan Curry", "Thosai"]),
 ("Mee Jawa Junction", "Halal", "Noodles & rojak", ["Mee Jawa", "Mee Bandung", "Mee Rebus", "Mee Kari", "Mee Goreng Mamak", "Maggi Goreng", "Bihun Goreng", "Kuey Teow Goreng", "Rojak Buah", "Rojak Pasembur", "Mee Soup", "Mee Jawa Special"]),
 ("Claypot Rice Studio", "Halal", "Claypot meals", ["Chicken Claypot Rice", "Mushroom Chicken Claypot", "Ginger Chicken Rice", "Claypot Curry Chicken", "Claypot Seafood Rice", "Claypot Beef Rice", "Claypot Egg Tofu", "Claypot Vermicelli", "Spicy Chicken Claypot", "Claypot Herb Chicken", "Claypot Mixed Veg Rice", "Claypot Combo Set"]),
 ("Kampung Kuih Corner", "Halal", "Traditional kuih", ["Kuih Lapis", "Seri Muka", "Onde-Onde", "Kuih Ketayap", "Kuih Talam", "Bingka Ubi", "Apam Balik", "Pulut Panggang", "Kuih Cara", "Cucur Udang", "Pisang Goreng", "Kuih Mixed Box"]),
 ("Seafood Sambal Wok", "Halal", "Seafood favourites", ["Sambal Prawn Rice", "Butter Prawn Rice", "Sambal Squid Rice", "Ikan 3 Rasa", "Sweet Sour Fish", "Fish Soup", "Seafood Fried Rice", "Seafood Noodle Soup", "Garlic Prawn Noodles", "Spicy Fish Curry", "Seafood Combo Set", "Tomyam Seafood"]),
 ("Breakfast Kopitiam", "Halal", "Breakfast & toast", ["Kaya Butter Toast", "Half Boiled Eggs", "Nasi Lemak Basic", "Chicken Sandwich", "Tuna Sandwich", "French Toast", "Roti Bakar", "Chicken Porridge", "Mee Soup Breakfast", "Peanut Butter Toast", "Breakfast Combo", "Pancakes"]),
 ("Teh Tarik Station", "Halal", "Hot & cold drinks", ["Teh Tarik", "Teh O Ais", "Kopi O", "White Coffee", "Milo Ais", "Milo Panas", "Nescafe Ais", "Bandung", "Sirap Limau", "Lemon Tea", "Matcha Latte", "Chocolate Latte"]),
 ("Fresh Juice Market", "Halal", "Fresh beverages", ["Watermelon Juice", "Orange Juice", "Apple Juice", "Carrot Juice", "Mango Juice", "Pineapple Juice", "Lime Juice", "Dragonfruit Juice", "Avocado Smoothie", "Papaya Smoothie", "Mixed Fruit Juice", "Coconut Water"]),
 ("Green Bowl", "Vegetarian", "Vegetable-based bowls", ["Garden Salad", "Roasted Pumpkin Bowl", "Avocado Rice Bowl", "Sweet Potato Bowl", "Chickpea Salad", "Quinoa Veg Bowl", "Cucumber Tofu Bowl", "Sesame Veg Bowl", "Grilled Corn Bowl", "Mushroom Grain Bowl", "Broccoli Sesame Bowl", "Veggie Combo Bowl"]),
 ("Veggie Noodle House", "Vegetarian", "Meat-free noodles", ["Mushroom Noodle Soup", "Vegetarian Kolo Mee", "Vegetable Laksa", "Tomato Mee Soup", "Sesame Noodles", "Spinach Noodles", "Tofu Curry Mee", "Pumpkin Noodle Soup", "Veggie Mee Goreng", "Herbal Noodle Soup", "Chilli Mushroom Noodles", "Vegetarian Noodle Set"]),
 ("Indian Vegetarian Kitchen", "Vegetarian", "Vegetarian Indian", ["Masala Dosa", "Plain Dosa", "Idli Sambar", "Vegetarian Biryani", "Dal Rice", "Paneer Curry", "Aloo Gobi", "Chana Masala", "Vegetable Korma", "Chapati Dal", "Poori Bhaji", "Vegetarian Thali"]),
 ("Mushroom & Tofu Lab", "Vegetarian", "Mushrooms & tofu", ["Crispy Mushroom Rice", "Black Pepper Mushroom", "Tofu Teriyaki Bowl", "Salt Pepper Tofu", "Mushroom Soup", "Tofu Claypot", "Mushroom Fried Rice", "Tofu Salad", "Mushroom Satay", "Ginger Tofu Noodles", "Tofu Curry Bowl", "Tofu Combo"]),
 ("Plant-Based Western", "Vegetarian", "Vegetarian western", ["Veggie Burger", "Mushroom Burger", "Tomato Pasta", "Pesto Pasta", "Mushroom Aglio Olio", "Vegetarian Pizza Slice", "Garlic Bread", "Pumpkin Soup", "Vegetarian Wrap", "Baked Potato", "Grilled Veg Sandwich", "Western Veg Combo"]),
 ("Tempeh & Greens", "Vegetarian", "Tempeh & local greens", ["Sambal Tempeh Rice", "Tempeh Salad", "Tempeh Wrap", "Tempeh Curry", "Kangkung Garlic Rice", "Mixed Veg Rice", "Tempeh Rendang", "Tempeh Stir Fry", "Tempeh Noodle Soup", "Green Curry Tofu", "Veggie Nasi Lemak", "Tempeh Special Set"]),
 ("Herbal Vegetarian Soup", "Vegetarian", "Soups & porridge", ["Herbal Mushroom Soup", "Pumpkin Soup", "Corn Soup", "Vegetarian ABC Soup", "Tomato Soup", "Ginger Tofu Soup", "Lotus Root Soup", "Vegetable Porridge", "Mushroom Porridge", "Seaweed Tofu Soup", "Clear Noodle Soup", "Soup Combo"]),
 ("Fruit & Sweet Treats", "Vegetarian", "Fruit & desserts", ["Fruit Salad", "Mango Sago", "Red Bean Soup", "Green Bean Soup", "Grass Jelly", "Cendol", "Ais Kacang", "Papaya Bowl", "Mango Pudding", "Banana Oat Bowl", "Coconut Jelly", "Fruit Platter"]),
 ("Heritage Kolo Mee", "Non-halal", "Traditional noodle dishes", ["Classic Pork Kolo Mee", "Red Kolo Mee", "Kolo Mee Special", "Kolo Mee Soup", "Dry Mee Pok", "Kampua Mee", "Pork Wonton Mee", "Pork Char Siu Mee", "Mince Pork Mee", "Pork Belly Mee", "Pork Dumpling Soup", "Heritage Combo"]),
 ("Pork Noodle Kitchen", "Non-halal", "Pork-based noodle soup", ["Pork Slice Noodles", "Pork Ball Soup", "Minced Pork Noodles", "Pork Liver Noodles", "Pork Rib Soup", "Pork Meatball Rice", "Pork Belly Soup", "Pork Kuey Teow", "Pork Vermicelli", "Pork Mee Sua", "Mixed Pork Soup", "Pork Noodle Combo"]),
 ("Roast Meat Rice", "Non-halal", "Roasted meats", ["Char Siu Rice", "Roast Pork Rice", "Mixed Roast Rice", "Char Siu Noodles", "Roast Pork Noodles", "Pork Belly Rice", "Roast Meat Platter", "Roast Pork Wantan", "Char Siu Fried Rice", "Pork Curry Rice", "Roast Pork Soup", "Roast Combo"]),
 ("Dumplings & Bao", "Non-halal", "Bao & dumplings", ["Pork Dumplings 6pc", "Pork Bao 2pc", "Char Siu Bao 2pc", "Pork Wonton Soup", "Pork Siu Mai", "Pork Gyoza 6pc", "Pork Sheng Jian Bao", "Pork Mushroom Bao", "Pork Chive Dumplings", "Braised Pork Bao", "Pork Noodle Dumpling Set", "Dumpling Combo"]),
 ("Chinese Wok Heritage", "Non-halal", "Traditional wok dishes", ["Pork Fried Rice", "Pork Fried Noodles", "Sweet Sour Pork", "Pork Ginger Rice", "Pork Claypot Rice", "Pork Chop Rice", "Pork Egg Fried Rice", "Pork Black Pepper Rice", "Pork Soup Noodles", "Pork Sambal Noodles", "Pork Mushroom Rice", "Heritage Wok Set"]),
]

COLORS = {"Halal": "#178E80", "Vegetarian": "#4B8F46", "Non-halal": "#B26B45"}

def seed_stalls():
    """Yield (name, demo category, cuisine, 12 menu names) for 25 stalls."""
    return STALLS


def menu_price_cents(stall_index, item_index):
    """Deterministic, editable teaching prices; do not represent actual vendors."""
    if stall_index in (7, 10, 11, 19):  # snacks / beverages / desserts
        base = 250 + ((item_index * 65 + stall_index * 21) % 750)
    else:
        base = 550 + ((item_index * 125 + stall_index * 35) % 1450)
    return int(round(base / 50) * 50)
