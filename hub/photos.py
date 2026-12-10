"""Original food-photo templates and per-item student-editable image assignments."""
from pathlib import Path
import json
import shutil
import re
from PIL import Image, ImageTk, ImageOps

# Each supplied dish has a display image; a student may replace any single image.
# Category images are illustrative, not verified photos of actual menu dishes.
KEYWORDS = [
    (('juice','smoothie','coconut water','orange','mango','watermelon','fruit drink'), 15),
    (('teh','tea','kopi','coffee','latte','milo','nescafe','bandung'), 14),
    (('soda','lemon','limau','sirap'), 16),
    (('satay','skewer','chicken wings'), 9),
    (('dumpling','wonton','bao','siew mai','siu mai','gyoza'), 12),
    (('laksa','curry mee','mee kari','tomyam'), 1),
    (('kolo mee','kampua','mee pok','wonton mee'), 2),
    (('nasi lemak','nasi kukus','nasi kerabu'), 3),
    (('char kuey','char kway','kuey teow goreng','fried noodle','mee goreng'), 4),
    (('mushroom','tofu','vegetarian','veggie','tempeh','salad','greens'), 5),
    (('herbal','clear soup','fish soup','noodle soup','porridge'), 6),
    (('grilled chicken','ayam bakar','ayam penyet','chicken rice','chicken set'), 7),
    (('fish ball','fishball','meatball','pork ball'), 8),
    (('pork','char siu','roast meat'), 10),
    (('rice','nasi','biryani'), 7),
]

class PhotoLibrary:
    """Resolves menu-item photos and stores safe local replacements by menu ID."""

    def __init__(self, assets):
        self.root=Path(assets)
        self.root.mkdir(parents=True,exist_ok=True)
        self.photos=self.root/'photos'
        self.custom=self.root/'custom_photos'
        self.custom.mkdir(exist_ok=True)
        self.index_path=self.root/'photo_assignments.json'
        try:
            self.mapping=json.loads(self.index_path.read_text(encoding='utf-8'))
            if not isinstance(self.mapping,dict):self.mapping={}
        except (OSError,ValueError):self.mapping={}
        self._tk_cache={}

    @staticmethod
    def default_index(item):
        text=(item.get('name','')+' '+item.get('stall_name','')).lower()
        for words,index in KEYWORDS:
            if any(word in text for word in words):return index
        return (int(item.get('stall_id',1))*7+int(item.get('id',1))*3)%12+1

    def filename(self,item):
        key=str(item['id'])
        custom=self.mapping.get(key)
        if isinstance(custom,str) and re.fullmatch(r'item_\d+\.jpg',custom) and (self.custom/custom).is_file():
            return custom
        return f'food_{self.default_index(item):02d}.jpg'

    def path(self,item):
        name=self.filename(item)
        return (self.custom if name.startswith('item_') else self.photos)/name

    def url(self,item):
        name=self.filename(item)
        return '/photos/custom/'+name if name.startswith('item_') else '/photos/'+name

    def image(self,item,size=(194,128)):
        key=(str(self.path(item)),size)
        if key not in self._tk_cache:
            im=Image.open(self.path(item)).convert('RGB')
            im=ImageOps.fit(im,size,method=Image.Resampling.LANCZOS)
            self._tk_cache[key]=ImageTk.PhotoImage(im)
        return self._tk_cache[key]

    def replace(self,item_id,source):
        source=Path(source)
        if not source.is_file():raise ValueError('Choose an existing picture file.')
        if source.stat().st_size>20_000_000:raise ValueError('Image file must be less than 20 MB.')
        with Image.open(source) as raw:
            image=ImageOps.fit(raw.convert('RGB'),(600,450),method=Image.Resampling.LANCZOS)
        name=f'item_{int(item_id)}.jpg'
        image.save(self.custom/name,'JPEG',quality=89,optimize=True)
        self.mapping[str(int(item_id))]=name
        self.index_path.write_text(json.dumps(self.mapping,indent=2),encoding='utf-8')
        self._tk_cache.clear()
        return self.custom/name

    def reset(self,item_id):
        self.mapping.pop(str(int(item_id)),None)
        self.index_path.write_text(json.dumps(self.mapping,indent=2),encoding='utf-8')
        self._tk_cache.clear()
