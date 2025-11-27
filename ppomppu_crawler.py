import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import pytz
import os
from config import KEYWORDS, PPOMPPU_URL, MAX_PAGES, DATA_DIR, REPORT_DIR
import time
import sys
import json
import pandas as pd

TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID_PPOMPPU')

# 한국 시간대
KST = pytz.timezone('Asia/Seoul')

def get_kst_now():
    """현재 한국 시간"""
    return datetime.now(KST)

def get_target_info(mode):
    """
    모드별 타겟 날짜와 시간 정보
    
    mode='manual': 수동 (파라미터로 받음)
    mode='hourly_06': 00:00~06:00
    mode='hourly_12': 06:00~12:00
    mode='hourly_18': 12:00~18:00
    mode='hourly_24': 18:00~24:00
    mode='yesterday': 어제 하루 (00:00~24:00)
    mode='past3days': 최근 3일 (어제부터 3일 전까지)
    """
    now = get_kst_now()
    today_str = now.strftime("%y/%m/%d")
    
    if mode == 'manual':
        # 수동: 오늘 포함 가능
        return {
            'dates': [today_str],
            'include_today': True,
            'time_range': None,
            'title': f"🔴 수동 실행",
            'subtitle': f"{now.strftime('%Y-%m-%d %H:%M')} (KST)"
        }
    
    elif mode.startswith('hourly_'):
        # 6시간마다: 오늘 해당 시간대만
        hour = int(mode.split('_')[1])
        
        if hour == 6:
            time_range_str = "00:00~06:00"
            start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_time = now.replace(hour=6, minute=0, second=0, microsecond=0)
        elif hour == 12:
            time_range_str = "06:00~12:00"
            start_time = now.replace(hour=6, minute=0, second=0, microsecond=0)
            end_time = now.replace(hour=12, minute=0, second=0, microsecond=0)
        elif hour == 18:
            time_range_str = "12:00~18:00"
            start_time = now.replace(hour=12, minute=0, second=0, microsecond=0)
            end_time = now.replace(hour=18, minute=0, second=0, microsecond=0)
        else:  # 24
            time_range_str = "18:00~24:00"
            start_time = now.replace(hour=18, minute=0, second=0, microsecond=0)
            end_time = now
        
        return {
            'dates': [today_str],
            'include_today': True,
            'time_range': (start_time, end_time),
            'title': f"⏰ {time_range_str} 게시물",
            'subtitle': f"{now.strftime('%Y-%m-%d %H:%M')} 수집 (KST)"
        }
    
    elif mode == 'yesterday':
        # 어제 하루
        yesterday = now - timedelta(days=1)
        yesterday_str = yesterday.strftime("%y/%m/%d")
        
        return {
            'dates': [yesterday_str],
            'include_today': False,
            'time_range': None,
            'title': f"📅 어제 하루 정리",
            'subtitle': f"{yesterday.strftime('%Y-%m-%d')} (어제)"
        }
    
    else:  # past3days
        # 최근 3일 (어제부터)
        dates = []
        date_strs = []
        
        for i in range(1, 4):
            date = now - timedelta(days=i)
            dates.append(date)
            date_strs.append(date.strftime("%y/%m/%d"))
        
        date_range = f"{dates[-1].strftime('%m/%d')} ~ {dates[0].strftime('%m/%d')}"
        
        return {
            'dates': date_strs,
            'include_today': False,
            'time_range': None,
            'title': f"📊 최근 3일 정리",
            'subtitle': f"{date_range} ({dates[-1].strftime('%Y-%m-%d')} ~ {dates[0].strftime('%Y-%m-%d')})"
        }

def parse_post_time(date_text, today_str):
    """
    게시물 시간 파싱
    date_text: "08:30:15" 또는 "25/11/15"
    """
    if ':' in date_text:
        # 오늘 게시물 - 시간으로 표시
        try:
            time_parts = date_text.split(':')
            hour = int(time_parts[0])
            minute = int(time_parts[1])
            
            now = get_kst_now()
            post_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            return {
                'date': today_str,
                'time': date_text,
                'datetime': post_time,
                'display': f"{today_str} {date_text}"
            }
        except:
            return None
    else:
        # 과거 게시물 - 날짜로 표시
        return {
            'date': date_text,
            'time': None,
            'datetime': None,
            'display': date_text
        }

def get_posts_from_page(page_num, target_info):
    """특정 페이지에서 게시물 가져오기"""
    url = f"{PPOMPPU_URL}&page={page_num}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml',
        'Accept-Language': 'ko-KR,ko;q=0.9',
        'Referer': 'https://www.ppomppu.co.kr/'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.encoding = 'euc-kr'
        soup = BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return [], False
    
    posts = []
    should_continue = False
    
    # 가장 많은 row를 가진 테이블 선택
    tables = soup.find_all('table')
    if not tables:
        return [], False
    
    main_table = max(tables, key=lambda t: len(t.find_all('tr')))
    rows = main_table.find_all('tr')
    
    target_dates = target_info['dates']
    include_today = target_info['include_today']
    time_range = target_info.get('time_range')
    
    now = get_kst_now()
    today_str = now.strftime("%y/%m/%d")
    
    for row in rows:
        try:
            tds = row.find_all('td')
            if len(tds) < 3:
                continue
            
            # 제목과 링크
            title_link = row.find('a', href=lambda h: h and 'no=' in h)
            if not title_link:
                continue
            
            title_span = title_link.find('span')
            title = title_span.text.strip() if title_span else title_link.text.strip()
            
            if not title or len(title) < 3:
                continue
            
            href = title_link.get('href', '')
            if href.startswith('http'):
                link = href
            elif href.startswith('/'):
                link = "https://www.ppomppu.co.kr" + href
            else:
                link = "https://www.ppomppu.co.kr/zboard/" + href
            
            # 날짜 찾기
            date_text = None
            for td in tds:
                text = td.text.strip()
                if ('/' in text or ':' in text) and len(text) <= 10:
                    date_text = text
                    break
            
            if not date_text:
                continue
            
            # 시간 파싱
            post_info = parse_post_time(date_text, today_str)
            if not post_info:
                continue
            
            # 오늘 게시물 필터링
            if post_info['time']:  # 오늘 게시물
                if not include_today:
                    should_continue = True
                    continue
                
                # 시간대 필터링
                if time_range:
                    start_time, end_time = time_range
                    post_time = post_info['datetime']
                    
                    if not (start_time <= post_time < end_time):
                        should_continue = True
                        continue
                
                posts.append({
                    'title': title,
                    'link': link,
                    'date': post_info['display'],
                    'sort_key': post_info['datetime'].isoformat() if post_info['datetime'] else now.isoformat()
                })
                should_continue = True
            
            # 과거 게시물 필터링
            else:
                if post_info['date'] in target_dates:
                    posts.append({
                        'title': title,
                        'link': link,
                        'date': post_info['display'],
                        'sort_key': post_info['date']
                    })
                    should_continue = True
                elif target_dates and post_info['date'] >= min(target_dates):
                    should_continue = True
                
        except Exception as e:
            continue
    
    return posts, should_continue

def get_posts(mode):
    """게시물 수집"""
    target_info = get_target_info(mode)
    
    print(f"\n🎯 Target: {target_info['title']}")
    print(f"   {target_info['subtitle']}")
    print(f"   Dates: {target_info['dates']}")
    
    all_posts = []
    
    for page in range(1, MAX_PAGES + 1):
        print(f"\n{'='*60}")
        print(f"📖 PAGE {page}/{MAX_PAGES}")
        print(f"{'='*60}")
        
        posts, should_continue = get_posts_from_page(page, target_info)
        
        if posts:
            all_posts.extend(posts)
            print(f"  ✅ Found {len(posts)} posts")
        
        if not should_continue and page >= 2:
            print(f"  🛑 Stopping")
            break
        
        if page < MAX_PAGES:
            time.sleep(2)
    
    return all_posts, target_info

def filter_by_keywords(posts):
    """키워드로 필터링"""
    print(f"\n{'='*60}")
    print(f"🔍 Filtering: {KEYWORDS}")
    print(f"{'='*60}")
    
    filtered = []
    for post in posts:
        title_lower = post['title'].lower()
        for keyword in KEYWORDS:
            if keyword.lower() in title_lower:
                post['matched_keyword'] = keyword
                filtered.append(post)
                print(f"  ✓ [{post['date']}] {post['title'][:50]}")
                break
    
    print(f"\n📊 {len(filtered)}/{len(posts)} matched")
    return filtered

def save_to_files(all_posts, filtered_posts, target_info, mode):
    """데이터를 JSON, Excel, Markdown으로 저장"""
    now = get_kst_now()
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    date_str = now.strftime("%Y-%m-%d")
    
    # 디렉토리 생성
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)
    
    # 1. JSON 저장 (원본 데이터)
    json_file = f"{DATA_DIR}/ppomppu_{mode}_{timestamp}.json"
    data = {
        'collection_time': now.isoformat(),
        'mode': mode,
        'target_info': {
            'title': target_info['title'],
            'subtitle': target_info['subtitle'],
            'dates': target_info['dates']
        },
        'statistics': {
            'total_collected': len(all_posts),
            'keyword_matched': len(filtered_posts),
            'keywords': KEYWORDS
        },
        'all_posts': all_posts,
        'filtered_posts': filtered_posts
    }
    
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✅ JSON saved: {json_file}")
    
    # 2. Excel 저장 (필터링된 데이터)
    if filtered_posts:
        excel_file = f"{DATA_DIR}/ppomppu_{mode}_{timestamp}.xlsx"
        df = pd.DataFrame(filtered_posts)
        
        # 컬럼 순서 조정
        columns = ['date', 'matched_keyword', 'title', 'link', 'sort_key']
        df = df[columns]
        
        df.to_excel(excel_file, index=False, sheet_name='뽐뿌알뜰폰')
        print(f"✅ Excel saved: {excel_file}")
    
    # 3. Markdown 리포트 저장
    md_file = f"{REPORT_DIR}/ppomppu_{mode}_{date_str}.md"
    
    md_content = f"""# 📱 뽐뿌 알뜰폰 분석 리포트

## 📊 수집 정보
- **수집 시각**: {now.strftime('%Y-%m-%d %H:%M:%S')} (KST)
- **실행 모드**: {mode}
- **대상 기간**: {target_info['title']}
- **세부 기간**: {target_info['subtitle']}

## 🔑 검색 키워드
{', '.join(KEYWORDS)}

## 📈 수집 통계
- **전체 수집**: {len(all_posts)}개
- **키워드 매칭**: {len(filtered_posts)}개
- **매칭률**: {len(filtered_posts)/len(all_posts)*100:.1f}% (매칭/전체)

## 📋 매칭된 게시물

"""
    
    if filtered_posts:
        # 날짜별로 그룹화
        posts_by_date = {}
        for post in filtered_posts:
            date = post['date']
            if date not in posts_by_date:
                posts_by_date[date] = []
            posts_by_date[date].append(post)
        
        # 날짜 역순으로 작성
        for date in sorted(posts_by_date.keys(), reverse=True):
            date_posts = posts_by_date[date]
            md_content += f"\n### 📅 {date} ({len(date_posts)}개)\n\n"
            
            for idx, post in enumerate(date_posts, 1):
                md_content += f"{idx}. **{post['title']}**\n"
                md_content += f"   - 🔑 키워드: {post['matched_keyword']}\n"
                md_content += f"   - 🔗 [링크]({post['link']})\n\n"
    else:
        md_content += "❌ 키워드에 매칭된 게시물이 없습니다.\n"
    
    md_content += f"\n---\n*Generated at {now.strftime('%Y-%m-%d %H:%M:%S')} KST*\n"
    
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"✅ Markdown saved: {md_file}")
    
    return {
        'json_file': json_file,
        'excel_file': excel_file if filtered_posts else None,
        'md_file': md_file
    }

def send_telegram(message):
    """텔레그램 전송 (요약만)"""
    if not TELEGRAM_CHAT_ID:
        return None
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        response = requests.post(url, data=data)
        return response.json()
    except:
        return None

def main():
    # 실행 모드 확인
    mode = sys.argv[1] if len(sys.argv) > 1 else 'past3days'
    
    print(f"\n{'='*70}")
    print(f"🤖 뽐뿌 크롤러 - {mode.upper()}")
    print(f"{'='*70}")
    
    if not TELEGRAM_CHAT_ID:
        print("❌ TELEGRAM_CHAT_ID not set!")
        return
    
    # 1. 데이터 수집
    all_posts, target_info = get_posts(mode)
    print(f"\n📊 Collected: {len(all_posts)}")
    
    # 2. 키워드 필터링
    filtered = filter_by_keywords(all_posts)
    print(f"\n✅ Matched: {len(filtered)}")
    
    # 3. 파일 저장 (JSON, Excel, Markdown)
    print(f"\n{'='*60}")
    print("💾 Saving to files...")
    print(f"{'='*60}")
    saved_files = save_to_files(all_posts, filtered, target_info, mode)
    
    # 4. Telegram 요약만 전송
    now = get_kst_now()
    summary = f"📱 <b>뽐뿌 알뜰폰 분석 완료</b>\n\n"
    summary += f"🎯 {target_info['title']}\n"
    summary += f"📅 {target_info['subtitle']}\n\n"
    summary += f"📊 <b>수집 결과</b>\n"
    summary += f"  • 전체 수집: {len(all_posts)}개\n"
    summary += f"  • 키워드 매칭: {len(filtered)}개\n"
    summary += f"  • 매칭률: {len(filtered)/len(all_posts)*100:.1f}%\n\n"
    summary += f"🔑 <b>검색 키워드</b>\n"
    summary += f"{', '.join(KEYWORDS[:5])}"
    if len(KEYWORDS) > 5:
        summary += f" 외 {len(KEYWORDS)-5}개\n"
    else:
        summary += "\n"
    summary += f"\n💾 <b>저장된 파일</b>\n"
    summary += f"  • JSON: ✅\n"
    summary += f"  • Excel: {'✅' if saved_files['excel_file'] else '❌'}\n"
    summary += f"  • Markdown: ✅\n"
    summary += f"\n🕐 {now.strftime('%Y-%m-%d %H:%M')} KST"
    
    send_telegram(summary)
    
    print("\n✅ Done\n")

if __name__ == "__main__":
    main()
