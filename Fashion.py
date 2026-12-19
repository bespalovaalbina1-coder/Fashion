from http.cookiejar import unmatched

import pandas as pd # Импортируем необходимые библиотеки
from IPython.core.pylabtools import figsize
from jupyter_core.migrate import regex

df=pd.read_csv("C:/Users/HUAWEI/Downloads/ae_com.csv") # извлекаем необходимый дадасет
print(df.head()) # Проверяем первые 5 строк таблицы
print(df.shape) # Узнаем симло строк и число колонок
print(df.info()) # Проверяем типы колонок и пропуски
###На данном этапе видим что в двух колонках (rating, review_count) имеем пропуски.
###В данном случае не у всех товаров есть отзывы.
###Колонки mrp и price имеют тип str, перед анализом необходимо превратить в числа и ничего не потерять.
print('===Примеры сырых цен===')
print(df['price'].unique()[:10])
print(df['mrp'].unique()[:10])
rows_befor=len(df)
for col in ['price', 'mrp']:
    df[col]=df[col].str.replace(r'[^\d.]', '', regex=True)
    df[col]=pd.to_numeric(df[col], errors='coerce')
print('=== Проверка потерь===')
print('Строк всего:', rows_befor)
print('Пустых price:', df['price'].isna().sum())
print('Пустых mrp:', df['mrp'].isna().sum())
print('Нулевых или зачеркнутых price:', (df['price']<0).sum())
print('Цена выше зачеркнутой (price>mrp):', (df['price']>df['mrp']).sum())
print('=== Цены после очистки===')
print(df[['mrp', 'price']].describe())
###1. В Aerie скидка встроена в прайс: медианный товар продается на 41% дешевле зачеркнутой цены.
# Можно утверждать здесь скидка-системная стратегия, а не акция.
###2. Базовый ассортимент дешевый: половина товаров стоит меньше 13.47$
# Медиана в 13.47$ при максимуме 51.09$ и среднем 16.21$ говорит о том что дорогих позиций мало.
###3. Аномалий вида 0 или 99999 в данных нет.
###4. Все 28328 значений превратились в числа, нулевых потерь нет, отрицательных или бессмысленных пар "цена выше зачеркнутой" нет.
###5. Разрыв 29%(по средним) и 41%(по медианам)- не "две разные скидки", а признак асимметричного распределения:
# небольшое количество товаров с большой скидкой тянет среднее вверх. Точную картину покажет гистограмма скидок.
categories={      # Формируем категории товаров.
    'bra': ['bra', 'push-up', 'classic', 'tomgirl', 'collection', 'longline',
            'bridget', 'hannah', 'audrey', 'lorna jane', 'katie', 'brooke',
            'push', 'padded', 'demi', 'scoop', 'full coverage', 'wireless', 'plunge'],
    'panty': ['panty', 'panties', 'brief', 'hiphugger', 'cheekies', 'thong',
              'hipster', 'cheekster', 'short', 'bottom', 'undies'],
    'bikini': ['bikini', 'triangle', 'one-piece', 'one piece', 'high-neck', 'hineck'],
    'top': ['tee', 'top', 'tank', 'halter', 'bandeau', 'racerback', 'cami', 'crop'],
    'lingerie': ['slip', 'garter', 'babydoll', 'lingerie', 'teddy', 'sleepwear',
                 'fishnet', 'robe', 'kimono', 'bodysuit', 'romper', 'tunic'],
    'shapewear': ['shapewear', 'bustier'],
    'socks': ['sock'],
    'leggings': ['legging'],
    'bottle': ['bottle'],
    'hoodie': ['full-zip'],
    'kit':['kit', 'duffle'],
    'petal': ['petal']
}
def standardize_category(row):
    cat=str(row['product_category']).lower()
    name=str(row['product_name']).lower()
    for group, items in categories.items():
        for item in items:
            if item in cat:
                return group
    for group, items in categories.items():
        for item in items:
            if item in name:
                return group
    return 'other'
df['product_group']=df.apply(standardize_category, axis=1)
print('### Группы товаров ###')
print(df['product_group'].value_counts())
unmatched=df[df['product_group']=='other']
print(f'\nНе распознано: {len(unmatched)/len(df)*100:.1f}%)')
### Из 28 328 товаров: 12 850-трусы 12 201-бюстгальтеры. Это 88.4% всей витрины.
# Фокус ценовой политики и скидок должен быть именно на эти категории-они приносят основной объем.
### Создадим для просмотра таблицу скидок по группам.
df['discount']=df['mrp']-df['price']
df['discount_pct']=(df['discount']*100/df['mrp']).round(1)
print('\n=== Скидки по группам товаров===')
print(df.groupby('product_group')['discount_pct']
      .agg(['mean', 'median', 'count'])
      .round(1)
      .sort_values('median', ascending=False))
### Исходя из данных таблицы можем сделать вывод-скидки распределены по категориям стратегически.
#Бра и топы дисконтируются глубоко: медиана 40% у обеих групп. В то время как самая массовая категория трусы-почти не дисконтируются: медиана 0%
#Бюстгальтеры Aerie продаются по схеме "высокий прайс-постоянная скидка", а трусы по фиксированной цене.
#Средние скидки по пантис и бикини(0.1% и 15.1%) при медиане 0%. Значит у обеих групп имеется заметный "хвост"
# товаров с большими скидками. Проверим это с помощью гистограмм.
import matplotlib.pyplot as plt
fig, axes=plt.subplots(2, 2, figsize=(12,8))
groups=['bra', 'top', 'bikini', 'panty']
for ax, group in zip(axes.flat, groups):
    data=df[df['product_group']==group]['discount_pct']
    ax.hist(data, bins=40, color='#4C72B0')
    ax.set_title(f'{group} (n={len(data)}')
    ax.set_xlabel('Скидка, %')
    ax.set_ylabel('Число товаров')
plt.suptitle('Распределение скидок по группам товаров (Aerie)')
plt.tight_layout()
plt.savefig('discount_histograms.png', dpi=150)
plt.show()
### Исходя из гистограмм делаем вывод, что скидки задаются фиксированными
## уровнями 30\40\50%, а не произвольно. У bra и top вся масса сосредоточена
##на этих трех уровнях. Panty почти полностью без скидок (медиана 0%), а
## bikini - дисконтируется точечно, похоже на сезонные распродажи. Асимметрия
## mean\median объясняется дискретной структурой уровней, а не выбросами.