\ --- 乱数生成器の定義（標準にない環境向けの線形合同法） ---
variable seed
\ utime drop seed !  \ 現在時刻でシードを初期化
1234 seed !

: rand ( -- u )
  seed @ 1103515245 * 12345 + dup seed ! 16 rshift ;

: coin ( -- 0|1 )
  rand 1 and ;

\ --- メイン処理 ---
: hokuto ( -- )
  0  \ 直近5回の履歴を保持するスタック上の値（初期値0）
  begin
    1 lshift 31 and  \ 履歴を左に1ビットずらし、下位5ビットのみ残す
    0xffffffff and
    coin if
      ." た" 1 or    \ 1なら「た」を出力し、履歴の末尾ビットを1にする
    else
      ." あ"         \ 0なら「あ」を出力（末尾ビットは0のまま）
    then
    dup 15 =         \ 履歴が 01111 (2進数) = 15 (10進数) か判定
  until
  drop               \ ループ終了後、スタック上の履歴値を破棄
  cr ." お前はもう死んでいる" cr ;

\ 実行
hokuto
