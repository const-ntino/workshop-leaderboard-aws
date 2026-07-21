// Placar Global - Unity (C#), qualquer versao com UnityWebRequest.
// Anexe num GameObject persistente. Mesmas regras: assincrono + fila offline.
using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;

public class Placar : MonoBehaviour
{
    const string API = "https://SEU-ID.execute-api.us-east-1.amazonaws.com";
    const string TOKEN = "token-do-time";

    readonly Queue<(string player, int score)> filaOffline = new();

    [Serializable] class ScoreBody { public string player; public int score; }
    [Serializable] class Entrada { public string player; public int score; }
    [Serializable] class TopResposta { public Entrada[] top; }

    public void EnviarScore(string player, int score) =>
        StartCoroutine(PostScore(player, score));

    IEnumerator PostScore(string player, int score)
    {
        var json = JsonUtility.ToJson(new ScoreBody { player = player, score = score });
        using var req = new UnityWebRequest(API + "/scores", "POST");
        req.uploadHandler = new UploadHandlerRaw(System.Text.Encoding.UTF8.GetBytes(json));
        req.downloadHandler = new DownloadHandlerBuffer();
        req.SetRequestHeader("Content-Type", "application/json");
        req.SetRequestHeader("X-Team-Token", TOKEN);
        yield return req.SendWebRequest();
        if (req.result != UnityWebRequest.Result.Success)
            filaOffline.Enqueue((player, score));
    }

    public void ReenviarPendentes()
    {
        while (filaOffline.Count > 0)
        {
            var (p, s) = filaOffline.Dequeue();
            EnviarScore(p, s);
        }
    }

    public void BuscarTop10(Action<Entrada[]> aoReceber) =>
        StartCoroutine(GetTop(aoReceber));

    IEnumerator GetTop(Action<Entrada[]> aoReceber)
    {
        using var req = UnityWebRequest.Get(API + "/scores?limit=10");
        yield return req.SendWebRequest();
        if (req.result == UnityWebRequest.Result.Success)
            aoReceber(JsonUtility.FromJson<TopResposta>(req.downloadHandler.text).top);
    }
}
