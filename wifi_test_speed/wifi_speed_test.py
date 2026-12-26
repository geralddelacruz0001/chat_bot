
import speedtest

def check_wifi_speed():
    print("================================")
    print("       WIFI SPEED TEST")
    print("================================")

    try:
        st = speedtest.Speedtest()
        print("Checking best server...")

        st.get_best_server()

        print("\nTesting Download Speed...")
        download = st.download() / 1_000_000

        print("Testing Upload Speed...")
        upload = st.upload() / 1_000_000

        ping = st.results.ping

        print("\n========== RESULTS ==========")
        print(f"Download : {download:.2f} Mbps")
        print(f"Upload   : {upload:.2f} Mbps")
        print(f"Ping     : {ping:.2f} ms")
        print("=============================")

    except Exception as e:
        print("Error:", e)

check_wifi_speed()
