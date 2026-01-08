#!/usr/bin/env python3
import asyncio
import json
import os
import sys
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.channels import GetFullChannelRequest
from config import API_ID, API_HASH, PHONE, CHANNEL_USERNAME, MESSAGES_LIMIT

class ChannelParser:
    def __init__(self):
        self.client = TelegramClient('session', API_ID, API_HASH)
        self.channel_data = {
            'channel_info': {},
            'messages': [],
            'statistics': {},
            'parsing_info': {},
            'tgstat_info': {}
        }
    
    async def connect(self):
        """Подключение к Telegram"""
        print("🔌 Подключаемся к Telegram...")
        await self.client.start(phone=PHONE)
        print("✅ Подключение успешно!")
    
    async def get_tgstat_info_manual(self):
        """Получение статистики с TGStat в ручном режиме"""
        url = f"https://tgstat.ru/channel/@{CHANNEL_USERNAME}/stat"
        print("\n" + "="*60)
        print("📊 РУЧНОЙ ВВОД ДАННЫХ ИЗ TGSTAT")
        print(f"1. Откройте в браузере страницу: {url}")
        print("2. Введите запрошенные ниже данные. Если данных нет, просто нажмите Enter.")
        print("="*60)

        # Используем sys.stdin.readline() для надежного ввода
        with open('/dev/stdin') as stdin:
            print("   > Введите 'Подписчики': ", end='', flush=True)
            subscribers = stdin.readline().strip() or "н/д"
            
            print("   > Введите 'Индекс цитирования': ", end='', flush=True)
            citation_index = stdin.readline().strip() or "н/д"
            
            print("   > Введите 'Средний охват 1 публикации': ", end='', flush=True)
            avg_reach_1_post = stdin.readline().strip() or "н/д"
            
            print("   > Введите 'ERR': ", end='', flush=True)
            err = stdin.readline().strip() or "н/д"

            print("   > Введите 'ERR24': ", end='', flush=True)
            err_24_hours = stdin.readline().strip() or "н/д"
            
            print("   > Введите 'Средний рекламный охват 1 публикации': ", end='', flush=True)
            avg_ad_reach_1_post = stdin.readline().strip() or "н/д"

            print("   > Введите 'Вовлеченность подписчиков (ER)': ", end='', flush=True)
            er = stdin.readline().strip() or "н/д"
        
        print("✅ Данные TGStat приняты.")

        return {
            'subscribers': subscribers,
            'citation_index': citation_index,
            'avg_reach_1_post': avg_reach_1_post,
            'err': err,
            'err_24_hours': err_24_hours,
            'avg_ad_reach_1_post': avg_ad_reach_1_post,
            'er': er,
            'source_url': url,
            'source_mode': 'manual'
        }

    async def get_channel_info(self):
        """Получение информации о канале"""
        print(f"📡 Получаем информацию о канале: {CHANNEL_USERNAME}")
        
        entity = await self.client.get_entity(CHANNEL_USERNAME)
        
        # Базовая информация
        channel_info = {
            'title': entity.title,
            'username': entity.username,
            'id': entity.id,
            'date_created': entity.date.isoformat() if hasattr(entity, 'date') else None
        }
        
        # Дополнительная информация
        try:
            full_channel = await self.client(GetFullChannelRequest(entity))
            channel_info.update({
                'participants_count': full_channel.full_chat.participants_count,
                'description': full_channel.full_chat.about or '',
            })
        except Exception as e:
            print(f"⚠️ Не удалось получить полную информацию: {e}")
            channel_info.update({
                'participants_count': 'недоступно',
                'description': 'недоступно'
            })
        
        self.channel_data['channel_info'] = channel_info
        
        print(f"   📝 Название: {channel_info['title']}")
        print(f"   👥 Подписчиков: {channel_info['participants_count']}")
        
        return entity
    
    async def parse_messages(self, entity):
        """Парсинг всех сообщений канала"""
        print(f"\n📚 Начинаем парсинг сообщений...")
        
        messages = []
        message_count = 0
        
        try:
            async for message in self.client.iter_messages(entity, limit=MESSAGES_LIMIT):
                message_count += 1
                
                message_data = {
                    'id': message.id,
                    'date': message.date.isoformat(),
                    'text': message.text or '',
                    'views': getattr(message, 'views', 0) or 0,
                    'forwards': getattr(message, 'forwards', 0) or 0,
                    'media': None,
                    'reply_to': None
                }
                
                if message.reply_to:
                    message_data['reply_to'] = {
                        'message_id': message.reply_to.reply_to_msg_id
                    }
                
                messages.append(message_data)
                
                if message_count % 10 == 0:
                    print(f"   📊 Обработано: {message_count} сообщений")
                
                if message_count % 20 == 0:
                    await asyncio.sleep(1)
                    
        except Exception as e:
            print(f"❌ Ошибка при парсинге: {e}")
        
        self.channel_data['messages'] = messages
        print(f"✅ Парсинг завершен! Обработано: {message_count} сообщений")
        
        return message_count
    
    def calculate_statistics(self):
        """Подсчет статистики"""
        messages = self.channel_data['messages']
        
        if not messages:
            return
        
        total_messages = len(messages)
        total_views = sum(msg['views'] for msg in messages)
        total_forwards = sum(msg['forwards'] for msg in messages)
        media_messages = [msg for msg in messages if msg['media']]
        text_messages = [msg for msg in messages if msg['text'] and not msg['media']]
        dates = [datetime.fromisoformat(msg['date']) for msg in messages]
        oldest_date = min(dates)
        newest_date = max(dates)
        
        statistics = {
            'total_messages': total_messages,
            'text_only_messages': len(text_messages),
            'media_messages': len(media_messages),
            'total_views': total_views,
            'total_forwards': total_forwards,
            'average_views': round(total_views / total_messages, 2) if total_messages > 0 else 0,
            'date_range': {
                'oldest': oldest_date.isoformat(),
                'newest': newest_date.isoformat(),
                'period_days': (newest_date - oldest_date).days
            }
        }
        
        self.channel_data['statistics'] = statistics
        
        print(f"\n📊 СТАТИСТИКА КАНАЛА (из Telegram):")
        print(f"   📝 Всего сообщений: {total_messages}")
        print(f"   💬 Только текст: {len(text_messages)}")
        print(f"   🖼️ С медиафайлами: {len(media_messages)}")
        print(f"   👁️ Всего просмотров: {total_views:,}")
        print(f"   📈 Среднее просмотров: {statistics['average_views']}")
        print(f"   📅 Период: {oldest_date.strftime('%Y-%m-%d')} - {newest_date.strftime('%Y-%m-%d')}")
    
    async def save_data(self):
        """Сохранение данных в JSON"""
        self.channel_data['parsing_info'] = {
            'parsed_at': datetime.now().isoformat(),
            'parser_version': '1.4-manual-stdin',
            'channel_username': CHANNEL_USERNAME
        }
        
        channel_title = self.channel_data.get('channel_info', {}).get('title')
        if self.channel_data.get('channel_info', {}).get('username'):
            safe_name = self.channel_data['channel_info']['username']
        else:
            safe_name = "".join(c for c in channel_title if c.isalnum() or c in (' ', '_')).rstrip().replace(' ', '_')

        filename = f"parsing_data/{safe_name}_data_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.channel_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 Данные сохранены в файл: {filename}")
        print(f"📁 Размер файла: {os.path.getsize(filename) / 1024:.1f} KB")
        
        return filename
    
    async def run_full_parsing(self):
        """Запуск полного парсинга"""
        try:
            await self.connect()
            entity = await self.get_channel_info()
            
            # Получаем данные из TGStat в ручном режиме
            tgstat_data = await self.get_tgstat_info_manual()
            self.channel_data['tgstat_info'] = tgstat_data
            
            message_count = await self.parse_messages(entity)
            self.calculate_statistics()
            await self.save_data()
            
            print(f"\n🎉 ПАРСИНГ ЗАВЕРШЕН УСПЕШНО!")
            
        except Exception as e:
            print(f"❌ Критическая ошибка: {e}")
        finally:
            if self.client.is_connected():
                await self.client.disconnect()
                print("🔌 Отключились от Telegram")

async def main():
    parser = ChannelParser()
    await parser.run_full_parsing()

if __name__ == "__main__":
    asyncio.run(main())
