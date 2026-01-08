import json
import os
import glob
from datetime import datetime
from collections import Counter
from config import CHANNEL_USERNAME

class SmartChannelAnalyzer:
    def __init__(self):
        self.channel_username = CHANNEL_USERNAME
        self.data_file = None
        self.data = None
        
    def find_data_file(self):
        """Автоматический поиск файла данных для канала"""
        print(f"🔍 Ищем данные для канала: {self.channel_username}")
        
        # Паттерн поиска файлов для этого канала
        pattern = f"parsing_data/{self.channel_username}_data_*.json"
        matching_files = glob.glob(pattern)
        
        if not matching_files:
            print(f"❌ Файлы данных для канала '{self.channel_username}' не найдены!")
            print(f"📋 Ожидаемый формат: {self.channel_username}_data_YYYYMMDD_HHMM.json")
            print(f"💡 Сначала запустите full_parser.py для канала {self.channel_username}")
            return False
            
        # Если несколько файлов - берем самый новый
        if len(matching_files) > 1:
            # Сортируем по дате модификации
            matching_files.sort(key=os.path.getmtime, reverse=True)
            print(f"📁 Найдено {len(matching_files)} файлов. Используем самый новый:")
            for i, file in enumerate(matching_files):
                marker = "👉" if i == 0 else "  "
                modified_time = datetime.fromtimestamp(os.path.getmtime(file))
                print(f"   {marker} {file} ({modified_time.strftime('%Y-%m-%d %H:%M')})")
        else:
            print(f"📄 Найден файл: {matching_files[0]}")
            
        self.data_file = matching_files[0]
        return True
    
    def load_data(self):
        """Загрузка данных канала"""
        if not self.find_data_file():
            return False
            
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
            
            print(f"✅ Данные загружены из: {self.data_file}")
            print(f"📊 Сообщений в файле: {len(self.data['messages'])}")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка загрузки файла {self.data_file}: {e}")
            return False
    
    def get_channel_info(self):
        """Получение информации о канале"""
        if not self.data:
            return None
            
        channel_info = self.data.get('channel_info', {})
        stats = self.data.get('statistics', {})
        
        info = {
            'title': channel_info.get('title', 'Неизвестно'),
            'username': channel_info.get('username', self.channel_username),
            'subscribers': channel_info.get('participants_count', 'Неизвестно'),
            'description': channel_info.get('description', ''),
            'total_messages': len(self.data['messages']),
            'total_views': stats.get('total_views', 0),
            'avg_views': stats.get('average_views', 0)
        }
        
        return info
    
    def analyze_content_types(self):
        """Анализ типов контента"""
        messages = self.data['messages']
        
        print("\n📊 АНАЛИЗ ТИПОВ КОНТЕНТА:")
        
        text_only = len([m for m in messages if m['text'] and not m['media']])
        with_media = len([m for m in messages if m['media']])
        replies = len([m for m in messages if m['reply_to']])
        
        print(f"   📝 Текстовые сообщения: {text_only}")
        print(f"   🖼️ С медиафайлами: {with_media}")
        print(f"   🔄 Ответы на сообщения: {replies}")
        
        # Типы медиа
        media_types = [m['media']['type'] for m in messages if m['media']]
        if media_types:
            media_counter = Counter(media_types)
            print(f"\n   🎬 Типы медиафайлов:")
            for media_type, count in media_counter.items():
                # Красивые названия типов
                pretty_names = {
                    'MessageMediaPhoto': '📸 Фотографии',
                    'MessageMediaDocument': '📄 Документы',
                    'MessageMediaPoll': '🗳️ Опросы',
                    'MessageMediaWebPage': '🔗 Веб-страницы',
                    'MessageMediaVideo': '🎥 Видео'
                }
                pretty_name = pretty_names.get(media_type, media_type)
                print(f"      {pretty_name}: {count}")
        
        return {
            'text_only': text_only,
            'with_media': with_media,
            'replies': replies,
            'media_types': dict(Counter(media_types)) if media_types else {}
        }
    
    def analyze_activity_by_time(self):
        """Анализ активности по времени"""
        messages = self.data['messages']
        
        # Конвертируем даты
        dates = [datetime.fromisoformat(msg['date']) for msg in messages]
        
        # Группировка по месяцам
        months = [date.strftime('%Y-%m') for date in dates]
        month_counter = Counter(months)
        
        print(f"\n📅 АКТИВНОСТЬ ПО МЕСЯЦАМ:")
        for month, count in sorted(month_counter.items()):
            # Красивое отображение месяца
            try:
                month_obj = datetime.strptime(month, '%Y-%m')
                month_name = month_obj.strftime('%B %Y')
                month_names_ru = {
                    'January': 'Январь', 'February': 'Февраль', 'March': 'Март',
                    'April': 'Апрель', 'May': 'Май', 'June': 'Июнь',
                    'July': 'Июль', 'August': 'Август', 'September': 'Сентябрь',
                    'October': 'Октябрь', 'November': 'Ноябрь', 'December': 'Декабрь'
                }
                for en, ru in month_names_ru.items():
                    month_name = month_name.replace(en, ru)
                print(f"   {month_name}: {count} сообщений")
            except:
                print(f"   {month}: {count} сообщений")
        
        # Группировка по дням недели
        weekdays = [date.strftime('%A') for date in dates]
        weekday_counter = Counter(weekdays)
        
        print(f"\n📆 АКТИВНОСТЬ ПО ДНЯМ НЕДЕЛИ:")
        day_names = {
            'Monday': 'Понедельник', 'Tuesday': 'Вторник', 'Wednesday': 'Среда', 
            'Thursday': 'Четверг', 'Friday': 'Пятница', 'Saturday': 'Суббота', 
            'Sunday': 'Воскресенье'
        }
        
        for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
            count = weekday_counter.get(day, 0)
            print(f"   {day_names[day]}: {count} сообщений")
        
        # Активность по часам
        hours = [date.hour for date in dates]
        hour_counter = Counter(hours)
        
        print(f"\n🕐 АКТИВНОСТЬ ПО ЧАСАМ:")
        peak_hours = hour_counter.most_common(3)
        for hour, count in peak_hours:
            print(f"   {hour:02d}:00 - {count} сообщений")
        
        return {
            'by_month': dict(month_counter),
            'by_weekday': dict(weekday_counter),
            'by_hour': dict(hour_counter)
        }
    
    def analyze_engagement(self):
        """Анализ вовлеченности"""
        messages = self.data['messages']
        
        # Сортируем по просмотрам
        sorted_by_views = sorted(messages, key=lambda x: x['views'], reverse=True)
        
        print(f"\n👁️ ТОП-5 ПОСТОВ ПО ПРОСМОТРАМ:")
        for i, msg in enumerate(sorted_by_views[:5], 1):
            date = datetime.fromisoformat(msg['date']).strftime('%Y-%m-%d %H:%M')
            text_preview = (msg['text'][:60] + "...") if len(msg['text']) > 60 else msg['text']
            if not text_preview:
                text_preview = "[медиа без текста]"
            
            print(f"   {i}. {date} | 👁 {msg['views']:,} просмотров")
            print(f"      {text_preview}")
            print()
        
        # Статистика просмотров
        views = [msg['views'] for msg in messages]
        avg_views = sum(views) / len(views) if views else 0
        median_views = sorted(views)[len(views)//2] if views else 0
        
        print(f"📈 СТАТИСТИКА ПРОСМОТРОВ:")
        print(f"   Среднее: {avg_views:.1f}")
        print(f"   Медиана: {median_views}")
        print(f"   Максимум: {max(views) if views else 0}")
        print(f"   Минимум: {min(views) if views else 0}")
        
        return {
            'top_posts': sorted_by_views[:5],
            'avg_views': avg_views,
            'median_views': median_views,
            'max_views': max(views) if views else 0,
            'min_views': min(views) if views else 0
        }
    
    def find_popular_words(self):
        """Поиск популярных слов"""
        messages = self.data['messages']
        
        # Собираем весь текст
        all_text = " ".join([msg['text'] for msg in messages if msg['text']])
        
        if not all_text:
            print(f"\n🔤 АНАЛИЗ СЛОВ: недостаточно текстового контента")
            return {}
        
        # Простой анализ слов
        words = all_text.lower().split()
        
        # Убираем служебные слова
        stop_words = {
            'и', 'в', 'на', 'с', 'по', 'для', 'не', 'что', 'это', 'как', 'или', 'но', 'а', 'о', 
            'из', 'у', 'к', 'до', 'от', 'при', 'за', 'под', 'над', 'между', 'через', 'без', 
            'та', 'те', 'то', 'же', 'бы', 'ли', 'уже', 'еще', 'только', 'даже', 'очень', 
            'всего', 'более', 'может', 'если', 'чтобы', 'когда', 'где', 'почему', 'зачем', 
            'сколько', 'который', 'которая', 'которое', 'которые', 'всех', 'была', 'были', 
            'будет', 'есть', 'была', 'него', 'неё', 'них', 'нас', 'нам', 'вас', 'вам'
        }
        
        # Фильтруем слова
        filtered_words = []
        for word in words:
            # Убираем знаки препинания
            clean_word = ''.join(char for char in word if char.isalpha())
            if len(clean_word) > 3 and clean_word not in stop_words:
                filtered_words.append(clean_word)
        
        word_counter = Counter(filtered_words)
        
        print(f"\n🔤 ТОП-10 ПОПУЛЯРНЫХ СЛОВ:")
        for word, count in word_counter.most_common(10):
            print(f"   '{word}': {count} раз")
        
        return dict(word_counter.most_common(20))
    
    def generate_summary_report(self):
        """Генерация итогового отчета"""
        info = self.get_channel_info()
        
        print(f"\n" + "="*60)
        print(f"📋 ИТОГОВЫЙ ОТЧЕТ ПО КАНАЛУ")
        print(f"="*60)
        
        print(f"\n🏷️ ОСНОВНАЯ ИНФОРМАЦИЯ (из Telegram):")
        print(f"   📺 Канал: {info['title']}")
        print(f"   🆔 Username: @{info['username']}")
        print(f"   👥 Подписчиков: {info['subscribers']:,}" if isinstance(info['subscribers'], int) else f"   👥 Подписчиков: {info['subscribers']}")
        print(f"   📊 Всего сообщений (в файле): {info['total_messages']:,}")
        
        if info['description']:
            desc_short = info['description'][:100] + "..." if len(info['description']) > 100 else info['description']
            print(f"   📝 Описание: {desc_short}")
        
        # >>> НОВЫЙ БЛОК ДЛЯ ОТОБРАЖЕНИЯ ДАННЫХ TGSTAT <<<
        tgstat_info = self.data.get('tgstat_info')
        if tgstat_info and not tgstat_info.get('error'):
            print(f"\n📊 СТАТИСТИКА TGSTAT (введенная вручную):")
            print(f"   👥 Подписчиков (TGStat): {tgstat_info.get('subscribers', 'н/д')}")
            print(f"   📈 Средний охват 1 поста: {tgstat_info.get('avg_reach_1_post', 'н/д')}")
            print(f"   📢 Средний рекламный охват 1 поста: {tgstat_info.get('avg_ad_reach_1_post', 'н/д')}")
            print(f"   ❤️ Вовлеченность подписчиков (ER): {tgstat_info.get('er', 'н/д')}")
            print(f"   🎯 ERR (24 часа): {tgstat_info.get('err_24_hours', 'н/д')}")
            print(f"   🔗 Индекс цитирования: {tgstat_info.get('citation_index', 'н/д')}")
        elif tgstat_info and tgstat_info.get('error'):
             print(f"\n📊 СТАТИСТИКА TGSTAT: не удалось загрузить ({tgstat_info['error']})")
        # >>> КОНЕЦ НОВОГО БЛОКА <<<

        print(f"\n📈 ПОКАЗАТЕЛИ ЭФФЕКТИВНОСТИ (из Telegram):")
        print(f"   👁️ Всего просмотров: {info['total_views']:,}")
        print(f"   📊 Среднее просмотров на пост: {info['avg_views']:.1f}")
        
        # Оценка эффективности
        if isinstance(info['subscribers'], int) and info['subscribers'] > 0 and info['avg_views'] > 0:
            engagement_rate = (info['avg_views'] / info['subscribers']) * 100
            print(f"   📈 Коэффициент вовлеченности (по данным Telegram): {engagement_rate:.1f}%")
            
            if engagement_rate > 20:
                rating = "🔥 Отлично"
            elif engagement_rate > 10:
                rating = "✅ Хорошо"
            elif engagement_rate > 5:
                rating = "⚡ Средне"
            else:
                rating = "⚠️ Низко"
            print(f"   🎯 Оценка: {rating}")
        
        print(f"\n💡 РЕКОМЕНДАЦИИ:")
        
        # Рекомендации на основе данных
        if info['avg_views'] > 100:
            print(f"   ✅ Высокая вовлеченность - продолжайте в том же духе!")
        else:
            print(f"   💡 Для роста вовлеченности попробуйте:")
            print(f"      • Больше интерактивного контента")
            print(f"      • Опросы и вопросы к аудитории") 
            print(f"      • Визуальный контент")
        
        # Информация о файле
        print(f"\n📁 ИСТОЧНИК ДАННЫХ:")
        print(f"   📄 Файл: {self.data_file}")
        file_size = os.path.getsize(self.data_file) / 1024
        print(f"   💾 Размер: {file_size:.1f} KB")
        
        parsing_info = self.data.get('parsing_info', {})
        if parsing_info.get('parsed_at'):
            parsed_date = datetime.fromisoformat(parsing_info['parsed_at'])
            print(f"   📅 Дата парсинга: {parsed_date.strftime('%Y-%m-%d %H:%M')}")
    
    def run_full_analysis(self):
        """Запуск полного анализа"""
        print(f"🚀 АНАЛИЗ КАНАЛА: {self.channel_username.upper()}")
        print("="*60)
        
        # Загружаем данные
        if not self.load_data():
            return False
        
        try:
            # Выполняем все виды анализа
            self.analyze_content_types()
            self.analyze_activity_by_time() 
            self.analyze_engagement()
            self.find_popular_words()
            self.generate_summary_report()
            
            print(f"\n🎉 Анализ канала '{self.channel_username}' завершен!")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка при анализе: {e}")
            return False

def main():
    """Основная функция"""
    analyzer = SmartChannelAnalyzer()
    
    print(f"🤖 УМНЫЙ АНАЛИЗАТОР TELEGRAM КАНАЛОВ")
    print(f"📺 Канал из конфига: {CHANNEL_USERNAME}")
    print("-" * 50)
    
    success = analyzer.run_full_analysis()
    
    if success:
        print(f"\n✨ Анализ успешно завершен!")
        print(f"💡 Для анализа другого канала измените CHANNEL_USERNAME в config.py")
    else:
        print(f"\n❌ Анализ не удался. Проверьте наличие файла данных для канала '{CHANNEL_USERNAME}'")

if __name__ == "__main__":
    main()