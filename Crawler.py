import os
import requests
import psycopg2
from time import sleep

# Get token and database info
TOKEN = os.getenv("GITHUB_TOKEN")
DB_URL = "postgresql://postgres:postgres@localhost:5433/postgres"

headers = {"Authorization": f"Bearer {TOKEN}"}
url = "https://api.github.com/graphql"

def fetch_repos(after_cursor=None):
    query = """
    query {
      search(query: "stars:>100", type: REPOSITORY, first: 50, after: AFTER_CURSOR) {
        pageInfo {
          endCursor
          hasNextPage
        }
        nodes {
          ... on Repository {
            name
            url
            stargazerCount
            owner {
              login
            }
          }
        }
      }
    }
    """.replace("AFTER_CURSOR", f"\"{after_cursor}\"" if after_cursor else "null")

    res = requests.post(url, json={"query": query}, headers=headers)
    print("Response:", res.status_code, res.text)  # Debugging
    data = res.json()

    if "errors" in data:
        print("GraphQL Error:", data["errors"])
        return None, None
    if "data" not in data:
        print("Unexpected response:", data)
        return None, None

    repos = data["data"]["search"]["nodes"]
    page_info = data["data"]["search"]["pageInfo"]
    return repos, page_info
    if res.status_code != 200:
        print("Error fetching:", res.text)
        sleep(60)
        return None, None
    data = res.json()
    repos = data["data"]["search"]["nodes"]
    page_info = data["data"]["search"]["pageInfo"]
    return repos, page_info

def insert_repos(conn, repos):
    with conn.cursor() as cur:
        for repo in repos:
            cur.execute(
                """
                INSERT INTO repos (name, stars, owner, url)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (url) DO UPDATE SET
                stars = EXCLUDED.stars,
                last_updated = CURRENT_TIMESTAMP;
                """,
                (repo["name"], repo["stargazerCount"], repo["owner"]["login"], repo["url"]),
            )
    conn.commit()

def main():
    conn = psycopg2.connect(DB_URL)
    cursor = None
    total = 0

    while total < 100000:
        repos, page_info = fetch_repos(cursor)
        if not repos:
            break
        insert_repos(conn, repos)
        total += len(repos)
        print(f"Inserted: {total}")
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]
        sleep(2)

    conn.close()

if __name__ == "__main__":
    main()
