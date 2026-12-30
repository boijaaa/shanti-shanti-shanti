from design import P,prompt
D=prompt('A').replace('各ランプを独立に確率1/2で点灯した','輪の中から一様にランプを1つ選び、その1つだけを点灯した')
E=prompt('A').replace('左隣・自身・右隣','左に1つの位置・自身・右に2つの位置')
if __name__=='__main__':
    for g,s in [('D',D),('E',E)]:
        (P/(g+'.txt')).write_text(s+'\n',encoding='utf-8')
